# orders/models.py  ← UPDATED — added payment_method = 'cod'
from django.db import models
from django.conf import settings
from pharmacy.models import Medicine


class Order(models.Model):

    STATUS_CHOICES = [
        ('pending',    'Pending'),
        ('processing', 'Processing'),
        ('dispatched', 'Dispatched'),
        ('delivered',  'Delivered'),
        ('cancelled',  'Cancelled'),
    ]

    PAYMENT_CHOICES = [
        ('cod', 'Cash on Delivery'),
    ]

    user             = models.ForeignKey(settings.AUTH_USER_MODEL,
                                         on_delete=models.CASCADE,
                                         related_name='orders')
    total_price      = models.FloatField(default=0)
    is_paid          = models.BooleanField(default=False)
    payment_method   = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default='cod')
    status           = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    delivery_address = models.TextField(blank=True, null=True)
    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'orders'
        ordering = ['-created_at']

    def __str__(self):
        return f"Order #{self.id} — {self.user.username} — {self.status}"


class OrderItem(models.Model):
    order      = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    medicine   = models.ForeignKey(Medicine, on_delete=models.CASCADE)
    quantity   = models.IntegerField(default=1)
    unit_price = models.FloatField(default=0)

    class Meta:
        db_table = 'order_items'

    @property
    def subtotal(self):
        return self.quantity * self.unit_price