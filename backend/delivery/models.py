# delivery/models.py  ← NEW (was completely empty)
# Delivery module: assigns a delivery rider to each paid order and tracks status

from django.db import models
from django.conf import settings
from orders.models import Order


class Delivery(models.Model):

    STATUS_CHOICES = [
        ('assigned',    'Assigned'),     # Rider assigned, not yet picked up
        ('picked_up',   'Picked Up'),    # Rider has collected the package
        ('in_transit',  'In Transit'),   # On the way
        ('delivered',   'Delivered'),    # Successfully delivered
        ('failed',      'Failed'),       # Delivery attempt failed
    ]

    order  = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='delivery')
    # rider is a User with role='delivery'
    rider  = models.ForeignKey(settings.AUTH_USER_MODEL,
                               on_delete=models.SET_NULL,
                               null=True, blank=True,
                               related_name='deliveries')
    status          = models.CharField(max_length=20, choices=STATUS_CHOICES, default='assigned')
    estimated_time  = models.CharField(max_length=50, blank=True, null=True,
                                       help_text="e.g. '30-45 minutes'")
    notes           = models.TextField(blank=True, null=True)
    assigned_at     = models.DateTimeField(auto_now_add=True)
    delivered_at    = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'deliveries'

    def __str__(self):
        return f"Delivery for Order #{self.order.id} — {self.status}"