# delivery/views.py  ← NEW (was completely empty)

from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth import get_user_model

from orders.models import Order
from .models import Delivery

User = get_user_model()


# ── ASSIGN DELIVERY ───────────────────────────────────────────────────────────
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def assign_delivery(request):
    """
    POST /api/delivery/assign/
    Body: { order_id, rider_id, estimated_time }
    Admin assigns a delivery rider to a paid order.
    """
    if request.user.role not in ('admin', 'pharmacy'):
        return Response({'error': 'Permission denied'}, status=403)

    order_id       = request.data.get('order_id')
    rider_id       = request.data.get('rider_id')
    estimated_time = request.data.get('estimated_time', '30-45 minutes')

    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        return Response({'error': 'Order not found'}, status=404)

    if not order.is_paid:
        return Response({'error': 'Cannot assign delivery — order is not paid yet'}, status=400)

    if hasattr(order, 'delivery'):
        return Response({'error': 'Delivery already assigned for this order'}, status=400)

    # Validate rider exists and has the correct role
    try:
        rider = User.objects.get(id=rider_id, role='delivery')
    except User.DoesNotExist:
        return Response({'error': 'Rider not found or does not have delivery role'}, status=404)

    delivery = Delivery.objects.create(
        order=order,
        rider=rider,
        estimated_time=estimated_time,
        status='assigned',
    )

    # Also update the order status
    order.status = 'dispatched'
    order.save()

    return Response({
        'message':        'Delivery assigned successfully',
        'delivery_id':    delivery.id,
        'order_id':       order.id,
        'rider':          rider.username,
        'estimated_time': delivery.estimated_time,
    }, status=201)


# ── TRACK DELIVERY (customer) ─────────────────────────────────────────────────
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def track_delivery(request, order_id):
    """
    GET /api/delivery/track/<order_id>/
    Customer tracks their delivery. Only the order owner can view it.
    """
    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        return Response({'error': 'Order not found'}, status=404)

    # Security: customer can only track their own orders
    if request.user.role not in ('admin', 'pharmacy') and order.user != request.user:
        return Response({'error': 'Permission denied'}, status=403)

    try:
        delivery = order.delivery
    except Delivery.DoesNotExist:
        return Response({
            'order_id':   order.id,
            'order_status': order.status,
            'message':    'Delivery not yet assigned. Your order is being prepared.',
            'delivery':   None,
        })

    return Response({
        'order_id':       order.id,
        'order_status':   order.status,
        'delivery': {
            'delivery_id':    delivery.id,
            'status':         delivery.status,
            'rider_name':     delivery.rider.username if delivery.rider else 'Not assigned',
            'rider_phone':    delivery.rider.phone if delivery.rider else None,
            'estimated_time': delivery.estimated_time,
            'assigned_at':    delivery.assigned_at,
            'delivered_at':   delivery.delivered_at,
            'notes':          delivery.notes,
        }
    })


# ── UPDATE DELIVERY STATUS (rider) ────────────────────────────────────────────
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def update_delivery_status(request, pk):
    """
    PATCH /api/delivery/<id>/update/
    Body: { status: 'picked_up'|'in_transit'|'delivered'|'failed', notes: '...' }
    Delivery rider updates their own delivery status.
    """
    try:
        delivery = Delivery.objects.get(pk=pk)
    except Delivery.DoesNotExist:
        return Response({'error': 'Delivery not found'}, status=404)

    # Only the assigned rider or admin can update
    if request.user.role != 'admin' and delivery.rider != request.user:
        return Response({'error': 'Permission denied — you are not the assigned rider'}, status=403)

    new_status = request.data.get('status')
    valid_statuses = ('assigned', 'picked_up', 'in_transit', 'delivered', 'failed')

    if new_status not in valid_statuses:
        return Response({'error': f'Invalid status. Choose from: {valid_statuses}'}, status=400)

    delivery.status = new_status
    delivery.notes  = request.data.get('notes', delivery.notes)

    # When marked delivered, record the timestamp and sync order status
    if new_status == 'delivered':
        delivery.delivered_at   = timezone.now()
        delivery.order.status   = 'delivered'
        delivery.order.save()
    elif new_status == 'failed':
        delivery.order.status = 'processing'   # Send back to pharmacy
        delivery.order.save()

    delivery.save()

    return Response({
        'message': 'Delivery status updated',
        'status':  delivery.status,
    })


# ── MY DELIVERIES (rider dashboard) ──────────────────────────────────────────
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_deliveries(request):
    """
    GET /api/delivery/my/
    Returns all deliveries assigned to the currently logged-in rider.
    """
    if request.user.role not in ('delivery', 'admin'):
        return Response({'error': 'Permission denied'}, status=403)

    deliveries = Delivery.objects.filter(rider=request.user).order_by('-assigned_at')

    data = []
    for d in deliveries:
        data.append({
            'delivery_id':      d.id,
            'order_id':         d.order.id,
            'customer_name':    d.order.user.username,
            'customer_phone':   d.order.user.phone,
            'delivery_address': d.order.delivery_address,
            'total_price':      d.order.total_price,
            'status':           d.status,
            'estimated_time':   d.estimated_time,
            'assigned_at':      d.assigned_at,
        })

    return Response(data)


# ── ALL DELIVERIES (admin) ─────────────────────────────────────────────────────
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def all_deliveries(request):
    """GET /api/delivery/all/ — Admin view of all deliveries."""
    if request.user.role not in ('admin', 'pharmacy'):
        return Response({'error': 'Permission denied'}, status=403)

    deliveries = Delivery.objects.all().order_by('-assigned_at')
    data = []
    for d in deliveries:
        data.append({
            'delivery_id':      d.id,
            'order_id':         d.order.id,
            'customer':         d.order.user.username,
            'rider':            d.rider.username if d.rider else 'Unassigned',
            'status':           d.status,
            'estimated_time':   d.estimated_time,
            'assigned_at':      d.assigned_at,
            'delivered_at':     d.delivered_at,
        })
    return Response(data)


# ── AVAILABLE RIDERS ───────────────────────────────────────────────────────────
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def available_riders(request):
    """
    GET /api/delivery/riders/
    Returns list of all delivery riders — so admin can pick one when assigning.
    """
    if request.user.role not in ('admin', 'pharmacy'):
        return Response({'error': 'Permission denied'}, status=403)

    riders = User.objects.filter(role='delivery', is_active=True)
    data = [{'id': r.id, 'username': r.username, 'phone': r.phone} for r in riders]
    return Response(data)