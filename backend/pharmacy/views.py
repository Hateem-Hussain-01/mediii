# pharmacy/views.py  ← FULLY FIXED VERSION
# Changes:
#   1. add/update/delete medicine now requires admin or pharmacy role
#   2. Added AI-based recommendation system (similar composition matching)
#   3. Added search and category filter
#   4. Added low-stock alert endpoint for pharmacists

from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from django.db.models import Q

from .models import Medicine
from .serializers import MedicineSerializer


# ── GET ALL MEDICINES (public) ────────────────────────────────────────────────
@api_view(['GET'])
@permission_classes([AllowAny])
def get_medicines(request):
    """
    GET /api/pharmacy/medicines/
    Supports: ?search=panadol  ?category=Antibiotic
    """
    queryset = Medicine.objects.filter(stock__gt=0)  # Only show in-stock medicines

    search   = request.query_params.get('search', '')
    category = request.query_params.get('category', '')

    if search:
        queryset = queryset.filter(
            Q(name__icontains=search) |
            Q(description__icontains=search) |
            Q(composition__icontains=search)
        )

    if category:
        queryset = queryset.filter(category=category)

    serializer = MedicineSerializer(queryset, many=True)
    return Response(serializer.data)


# ── GET SINGLE MEDICINE ───────────────────────────────────────────────────────
@api_view(['GET'])
@permission_classes([AllowAny])
def get_medicine_detail(request, pk):
    """GET /api/pharmacy/medicines/<id>/"""
    try:
        medicine = Medicine.objects.get(pk=pk)
        return Response(MedicineSerializer(medicine).data)
    except Medicine.DoesNotExist:
        return Response({'error': 'Medicine not found'}, status=404)


# ── ADD MEDICINE (admin/pharmacy only) ───────────────────────────────────────
@api_view(['POST'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def add_medicine(request):
    """
    POST /api/pharmacy/add/
    FIXED: Now checks that only admin/pharmacy roles can add medicines.
    """
    if request.user.role not in ('admin', 'pharmacy'):
        return Response({'error': 'Permission denied. Admin or Pharmacy role required.'}, status=403)

    serializer = MedicineSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response({'message': 'Medicine added', 'medicine': serializer.data}, status=201)
    return Response(serializer.errors, status=400)


# ── UPDATE MEDICINE (admin/pharmacy only) ─────────────────────────────────────
@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def update_medicine(request, pk):
    """PUT/PATCH /api/pharmacy/update/<id>/"""
    if request.user.role not in ('admin', 'pharmacy'):
        return Response({'error': 'Permission denied'}, status=403)

    try:
        medicine = Medicine.objects.get(pk=pk)
    except Medicine.DoesNotExist:
        return Response({'error': 'Medicine not found'}, status=404)

    serializer = MedicineSerializer(medicine, data=request.data, partial=(request.method == 'PATCH'))
    if serializer.is_valid():
        serializer.save()
        return Response({'message': 'Updated', 'medicine': serializer.data})
    return Response(serializer.errors, status=400)


# ── DELETE MEDICINE (admin/pharmacy only) ─────────────────────────────────────
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_medicine(request, pk):
    """DELETE /api/pharmacy/delete/<id>/"""
    if request.user.role not in ('admin', 'pharmacy'):
        return Response({'error': 'Permission denied'}, status=403)

    try:
        Medicine.objects.get(pk=pk).delete()
        return Response({'message': 'Deleted'})
    except Medicine.DoesNotExist:
        return Response({'error': 'Medicine not found'}, status=404)


# ── LOW STOCK ALERT (admin/pharmacy only) ─────────────────────────────────────
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def low_stock_medicines(request):
    """
    GET /api/pharmacy/low-stock/
    Returns medicines with stock below 10 — for pharmacist dashboard.
    """
    if request.user.role not in ('admin', 'pharmacy'):
        return Response({'error': 'Permission denied'}, status=403)

    threshold = int(request.query_params.get('threshold', 10))
    medicines = Medicine.objects.filter(stock__lt=threshold).order_by('stock')
    return Response(MedicineSerializer(medicines, many=True).data)


# ── AI RECOMMENDATION SYSTEM ──────────────────────────────────────────────────
@api_view(['GET'])
@permission_classes([AllowAny])
def recommend_alternatives(request, pk):
    """
    GET /api/pharmacy/recommend/<medicine_id>/

    AI-based alternative medicine recommendation.
    How it works:
    1. Get the composition of the requested medicine
    2. Find other medicines with the same active ingredients
    3. Prioritise by: (a) same category, (b) lower price, (c) in stock

    This is a rule-based recommendation (no ML model needed for FYP).
    You can upgrade it to use ML (TF-IDF, cosine similarity) later.
    """
    try:
        target = Medicine.objects.get(pk=pk)
    except Medicine.DoesNotExist:
        return Response({'error': 'Medicine not found'}, status=404)

    if not target.composition:
        return Response({
            'message': 'No composition data available for this medicine',
            'alternatives': []
        })

    # Step 1: Extract keywords from composition
    # Example: "Paracetamol 500mg" → ["paracetamol", "500mg"]
    composition_words = [w.strip().lower() for w in target.composition.replace(',', ' ').split()
                         if len(w.strip()) > 3]

    if not composition_words:
        return Response({'message': 'No alternatives found', 'alternatives': []})

    # Step 2: Build a query that matches ANY of the composition words
    query = Q()
    for word in composition_words:
        query |= Q(composition__icontains=word)

    # Step 3: Find alternatives — exclude the original medicine, only show in-stock
    alternatives = (
        Medicine.objects
        .filter(query)
        .exclude(pk=pk)
        .filter(stock__gt=0)
        .order_by('price')[:5]   # Top 5 cheapest alternatives
    )

    serializer = MedicineSerializer(alternatives, many=True)

    return Response({
        'target_medicine': MedicineSerializer(target).data,
        'matched_composition': target.composition,
        'alternatives': serializer.data,
        'count': len(serializer.data),
    })