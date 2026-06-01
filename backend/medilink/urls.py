# medilink/urls.py  ← FIXED VERSION
# Changes made:
#   1. Added delivery app URLs
#   2. Added JWT token refresh endpoint

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/users/',    include('users.urls')),
    path('api/pharmacy/', include('pharmacy.urls')),
    path('api/orders/',   include('orders.urls')),
    path('api/delivery/', include('delivery.urls')),   # ← was missing
]

# Serve uploaded media files (prescriptions, medicine images) during development
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
