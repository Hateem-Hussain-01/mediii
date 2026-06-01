# pharmacy/urls.py  ← FIXED
from django.urls import path
from . import views

urlpatterns = [
    path('medicines/',              views.get_medicines,          name='medicines'),
    path('medicines/<int:pk>/',     views.get_medicine_detail,    name='medicine_detail'),
    path('add/',                    views.add_medicine,           name='add_medicine'),
    path('update/<int:pk>/',        views.update_medicine,        name='update_medicine'),
    path('delete/<int:pk>/',        views.delete_medicine,        name='delete_medicine'),
    path('low-stock/',              views.low_stock_medicines,    name='low_stock'),
    path('recommend/<int:pk>/',     views.recommend_alternatives, name='recommend'),
]