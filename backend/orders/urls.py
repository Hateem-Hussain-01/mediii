# orders/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('create/',                    views.create_order,       name='create_order'),
    path('my/',                        views.get_user_orders,    name='my_orders'),
    path('confirm-cod/',               views.confirm_cod,        name='confirm_cod'),
    path('pay/status/<int:order_id>/', views.payment_status,     name='payment_status'),
    path('all/',                       views.get_all_orders,     name='all_orders'),
    path('<int:pk>/status/',           views.update_order_status,name='update_order_status'),
]