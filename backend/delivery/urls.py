# delivery/urls.py  ← NEW
from django.urls import path
from . import views

urlpatterns = [
    path('assign/',              views.assign_delivery,        name='assign_delivery'),
    path('my/',                  views.my_deliveries,          name='my_deliveries'),
    path('all/',                 views.all_deliveries,         name='all_deliveries'),
    path('riders/',              views.available_riders,       name='available_riders'),
    path('track/<int:order_id>/', views.track_delivery,        name='track_delivery'),
    path('<int:pk>/update/',     views.update_delivery_status, name='update_delivery_status'),
]