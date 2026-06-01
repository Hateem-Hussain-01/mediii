# users/views.py  ← FULLY FIXED VERSION
# Changes made:
#   1. register_view: no longer hardcodes role='admin' — uses 'user' default
#   2. login_view: uses check_password() correctly with AbstractBaseUser
#   3. upload_prescription: reads user from JWT token (not from request body)
#   4. Added get_profile view
#   5. Added proper permission decorators
#   6. Added admin-only views for managing users and prescriptions

from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model

from .models import Prescription
from .serializers import UserSerializer, PrescriptionSerializer

User = get_user_model()


# ── HELPER ────────────────────────────────────────────────────────────────────
def get_tokens_for_user(user):
    """Generate JWT access + refresh token pair for a user."""
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access':  str(refresh.access_token),
    }


# ── REGISTER ──────────────────────────────────────────────────────────────────
@api_view(['POST'])
@permission_classes([AllowAny])  # Anyone can register
def register_user(request):
    """
    POST /api/users/register/
    Body: { email, username, password, role (optional) }
    """
    email    = request.data.get('email', '').lower().strip()
    username = request.data.get('username', '').strip()
    password = request.data.get('password', '')
    # Only allow 'user', 'pharmacy', 'delivery' — never 'admin' through registration
    role = request.data.get('role', 'user')
    if role not in ('user', 'pharmacy', 'delivery'):
        role = 'user'

    if not email or not password:
        return Response({'error': 'Email and password required'}, status=400)

    if User.objects.filter(email=email).exists():
        return Response({'error': 'Email already registered'}, status=400)

    try:
        user = User.objects.create_user(
            email=email,
            username=username or email.split('@')[0],
            password=password,
            role=role
        )
        tokens = get_tokens_for_user(user)
        return Response({
            'message': 'Registration successful!',
            'user': UserSerializer(user).data,
            'tokens': tokens,
        }, status=201)

    except Exception as e:
        print("REGISTER ERROR:", e)
        return Response({'error': 'Something went wrong'}, status=500)


# ── LOGIN ─────────────────────────────────────────────────────────────────────
@api_view(['POST'])
@permission_classes([AllowAny])
def login_user(request):
    """
    POST /api/users/login/
    Body: { email, password }
    """
    email    = request.data.get('email', '').lower().strip()
    password = request.data.get('password', '')

    if not email or not password:
        return Response({'error': 'Email and password required'}, status=400)

    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        return Response({'error': 'Invalid credentials'}, status=401)

    # check_password() works correctly because User extends AbstractBaseUser
    if not user.check_password(password):
        return Response({'error': 'Invalid credentials'}, status=401)

    if not user.is_active:
        return Response({'error': 'Account is deactivated'}, status=403)

    tokens = get_tokens_for_user(user)
    return Response({
        'message': f'Welcome back, {user.username}!',
        'user_id': user.id,
        'email':   user.email,
        'role':    user.role,
        'tokens':  tokens,
        # Keep 'token' for backward compat with existing frontend
        'token':   tokens['access'],
    })


# ── LOGOUT ────────────────────────────────────────────────────────────────────
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_user(request):
    """
    POST /api/users/logout/
    Body: { refresh: "<refresh_token>" }
    Blacklists the refresh token so it can't be reused.
    """
    try:
        token = RefreshToken(request.data.get('refresh'))
        token.blacklist()
        return Response({'message': 'Logged out successfully'})
    except Exception:
        return Response({'error': 'Invalid token'}, status=400)


# ── MY PROFILE ────────────────────────────────────────────────────────────────
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_profile(request):
    """
    GET /api/users/profile/
    Returns the profile of the currently logged-in user (from JWT token).
    """
    return Response(UserSerializer(request.user).data)


# ── UPLOAD PRESCRIPTION ───────────────────────────────────────────────────────
@api_view(['POST'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def upload_prescription(request):
    """
    POST /api/users/upload/
    Header: Authorization: Bearer <token>
    File: prescription file (image or PDF)

    FIX: We now read the user from the JWT token (request.user),
    NOT from request.data['user_id'] — that was a security hole.
    """
    file = request.FILES.get('file')

    if not file:
        return Response({'error': 'No file provided'}, status=400)

    prescription = Prescription.objects.create(
        user=request.user,  # Taken from JWT — secure
        file=file
    )
    return Response({
        'message': 'Prescription uploaded successfully',
        'prescription_id': prescription.id,
        'status': prescription.status,
    }, status=201)


# ── MY PRESCRIPTIONS ──────────────────────────────────────────────────────────
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_prescriptions(request):
    """GET /api/users/prescriptions/ — List my own prescriptions."""
    prescriptions = Prescription.objects.filter(user=request.user).order_by('-uploaded_at')
    return Response(PrescriptionSerializer(prescriptions, many=True).data)


# ── ADMIN: ALL PRESCRIPTIONS ──────────────────────────────────────────────────
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def all_prescriptions(request):
    """
    GET /api/users/admin/prescriptions/
    Admin and pharmacists can view all prescriptions for verification.
    """
    if request.user.role not in ('admin', 'pharmacy'):
        return Response({'error': 'Permission denied'}, status=403)

    prescriptions = Prescription.objects.all().order_by('-uploaded_at')
    return Response(PrescriptionSerializer(prescriptions, many=True).data)


# ── ADMIN: UPDATE PRESCRIPTION STATUS ─────────────────────────────────────────
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def update_prescription_status(request, pk):
    """
    PATCH /api/users/admin/prescriptions/<id>/
    Body: { status: 'approved'|'rejected', notes: '...' }
    """
    if request.user.role not in ('admin', 'pharmacy'):
        return Response({'error': 'Permission denied'}, status=403)

    try:
        prescription = Prescription.objects.get(pk=pk)
    except Prescription.DoesNotExist:
        return Response({'error': 'Prescription not found'}, status=404)

    prescription.status = request.data.get('status', prescription.status)
    prescription.notes  = request.data.get('notes', prescription.notes)
    prescription.save()
    return Response({'message': 'Prescription updated', 'status': prescription.status})


# ── ADMIN: ALL USERS ──────────────────────────────────────────────────────────
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def all_users(request):
    """GET /api/users/admin/users/ — Admin only."""
    if request.user.role != 'admin':
        return Response({'error': 'Permission denied'}, status=403)

    users = User.objects.all().order_by('-created_at')
    return Response(UserSerializer(users, many=True).data)


# ── ADMIN: TOGGLE USER ACTIVE STATUS ─────────────────────────────────────────
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def toggle_user_status(request, pk):
    """
    PATCH /api/users/admin/users/<id>/toggle/
    Activate or deactivate a user account.
    """
    if request.user.role != 'admin':
        return Response({'error': 'Permission denied'}, status=403)

    try:
        user = User.objects.get(pk=pk)
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=404)

    user.is_active = not user.is_active
    user.save()
    return Response({'message': f'User {"activated" if user.is_active else "deactivated"}',
                     'is_active': user.is_active})

# ── ADD THIS to the bottom of users/views.py ──────────────────────────────────
# Admin system-wide stats endpoint

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_stats(request):
    """
    GET /api/users/admin/stats/
    Returns system-wide counts for the admin overview panel.
    Admin only.
    """
    if request.user.role != 'admin':
        return Response({'error': 'Permission denied'}, status=403)

    from orders.models import Order
    from pharmacy.models import Medicine
    from delivery.models import Delivery

    users     = User.objects.all()
    orders    = Order.objects.all()
    medicines = Medicine.objects.all()
    deliveries= Delivery.objects.all()

    paid_orders = orders.filter(is_paid=True)
    revenue     = sum(o.total_price for o in paid_orders)

    return Response({
        'users': {
            'total':    users.count(),
            'active':   users.filter(is_active=True).count(),
            'by_role': {
                'user':     users.filter(role='user').count(),
                'pharmacy': users.filter(role='pharmacy').count(),
                'delivery': users.filter(role='delivery').count(),
                'admin':    users.filter(role='admin').count(),
            },
        },
        'orders': {
            'total':   orders.count(),
            'paid':    paid_orders.count(),
            'revenue': revenue,
            'by_status': {
                'pending':    orders.filter(status='pending').count(),
                'processing': orders.filter(status='processing').count(),
                'dispatched': orders.filter(status='dispatched').count(),
                'delivered':  orders.filter(status='delivered').count(),
                'cancelled':  orders.filter(status='cancelled').count(),
            },
        },
        'medicines': {
            'total':     medicines.count(),
            'low_stock': medicines.filter(stock__lt=10).count(),
            'out_of_stock': medicines.filter(stock=0).count(),
        },
        'deliveries': {
            'total':   deliveries.count(),
            'active':  deliveries.exclude(status__in=['delivered','failed']).count(),
            'delivered': deliveries.filter(status='delivered').count(),
        },
    })