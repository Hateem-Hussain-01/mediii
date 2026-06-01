# orders/views.py  ← UPDATED — Easypaisa replaced with Cash on Delivery + Email
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth import get_user_model

from .models import Order, OrderItem
from pharmacy.models import Medicine
from .email_utils import (
    send_order_confirmation,
    send_dispatch_notification,
    send_cancellation_email,
)

User = get_user_model()


# ── CREATE ORDER ──────────────────────────────────────────────────────────────
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_order(request):
    """
    POST /api/orders/create/
    Body: { cart: [{ id, quantity }], address: "..." }
    Payment: Cash on Delivery — no online payment needed.
    Sends confirmation email automatically after order is created.
    """
    cart    = request.data.get('cart', [])
    address = request.data.get('address', '')

    if not cart:
        return Response({'error': 'Cart is empty'}, status=400)

    user  = request.user
    order = Order.objects.create(
        user=user,
        total_price=0,
        delivery_address=address,
        payment_method='cod',
        status='pending',
    )

    total_price = 0

    for item in cart:
        try:
            medicine = Medicine.objects.get(id=item['id'])
        except (Medicine.DoesNotExist, KeyError):
            continue

        quantity = int(item.get('quantity', 1))

        if medicine.stock < quantity:
            order.delete()
            return Response({
                'error': f'Insufficient stock for {medicine.name}. Available: {medicine.stock}'
            }, status=400)

        medicine.stock -= quantity
        medicine.save()

        total_price += medicine.price * quantity

        OrderItem.objects.create(
            order=order,
            medicine=medicine,
            quantity=quantity,
            unit_price=medicine.price,
        )

    order.total_price = total_price
    order.save()

    # Send confirmation email — won't crash the order if email fails
    email_sent = send_order_confirmation(order)

    return Response({
        'message':     'Order placed! A confirmation email has been sent.',
        'order_id':    order.id,
        'total_price': total_price,
        'payment':     'Cash on Delivery',
        'email_sent':  email_sent,
    }, status=201)


# ── GET MY ORDERS ─────────────────────────────────────────────────────────────
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_orders(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return Response(_serialize_orders(orders))


# ── GET ALL ORDERS (admin/pharmacy) ──────────────────────────────────────────
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_all_orders(request):
    if request.user.role not in ('admin', 'pharmacy'):
        return Response({'error': 'Permission denied'}, status=403)
    orders = Order.objects.all().order_by('-created_at')
    return Response(_serialize_orders(orders))


# ── UPDATE ORDER STATUS ────────────────────────────────────────────────────────
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def update_order_status(request, pk):
    """
    PATCH /api/orders/<id>/status/
    dispatched  → sends dispatch email to customer
    cancelled   → sends cancellation email to customer
    delivered   → marks is_paid=True (cash collected by rider)
    """
    if request.user.role not in ('admin', 'pharmacy'):
        return Response({'error': 'Permission denied'}, status=403)

    try:
        order = Order.objects.get(pk=pk)
    except Order.DoesNotExist:
        return Response({'error': 'Order not found'}, status=404)

    new_status = request.data.get('status')
    valid = ('pending', 'processing', 'dispatched', 'delivered', 'cancelled')

    if new_status not in valid:
        return Response({'error': f'Invalid status. Choose from: {valid}'}, status=400)

    old_status   = order.status
    order.status = new_status

    if new_status == 'delivered':
        order.is_paid = True   # COD collected on delivery

    order.save()

    # Email triggers
    email_sent = False
    if new_status == 'dispatched' and old_status != 'dispatched':
        email_sent = send_dispatch_notification(order)
    elif new_status == 'cancelled' and old_status != 'cancelled':
        email_sent = send_cancellation_email(order)

    return Response({
        'message':    f'Order status updated to {new_status}',
        'status':     order.status,
        'email_sent': email_sent,
    })


# ── COD CONFIRMATION ──────────────────────────────────────────────────────────
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def confirm_cod(request):
    """
    POST /api/orders/confirm-cod/
    Body: { order_id }
    Moves order from 'pending' to 'processing'.
    No payment charged — customer pays cash on delivery.
    """
    order_id = request.data.get('order_id')

    if not order_id:
        return Response({'error': 'order_id is required'}, status=400)

    try:
        order = Order.objects.get(id=order_id, user=request.user)
    except Order.DoesNotExist:
        return Response({'error': 'Order not found'}, status=404)

    if order.status != 'pending':
        return Response({'error': f'Order is already {order.status}'}, status=400)

    order.status = 'processing'
    order.save()

    return Response({
        'message':  'Order confirmed! Pharmacy will prepare it shortly.',
        'order_id': order.id,
        'status':   order.status,
        'payment':  'Cash on Delivery — pay when your order arrives',
    })


# ── PAYMENT STATUS ─────────────────────────────────────────────────────────────
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def payment_status(request, order_id):
    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        return Response({'error': 'Order not found'}, status=404)

    if request.user.role != 'admin' and order.user != request.user:
        return Response({'error': 'Permission denied'}, status=403)

    return Response({
        'order_id':       order.id,
        'is_paid':        order.is_paid,
        'status':         order.status,
        'total_price':    order.total_price,
        'payment_method': order.payment_method,
    })


# ── HELPER ────────────────────────────────────────────────────────────────────
def _serialize_orders(orders):
    data = []
    for order in orders:
        items = OrderItem.objects.filter(order=order).select_related('medicine')
        data.append({
            'order_id':         order.id,
            'total_price':      order.total_price,
            'is_paid':          order.is_paid,
            'payment_method':   getattr(order, 'payment_method', 'cod'),
            'status':           order.status,
            'delivery_address': order.delivery_address,
            'created_at':       order.created_at,
            'items': [
                {
                    'medicine':   item.medicine.name,
                    'quantity':   item.quantity,
                    'unit_price': item.unit_price,
                    'subtotal':   item.quantity * item.unit_price,
                }
                for item in items
            ],
        })
    return data