# users/urls.py  ← UPDATED — added admin/stats/ endpoint
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    # ── Auth ──────────────────────────────────────────────────────────────────
    path('register/',              views.register_user,   name='register'),
    path('login/',                 views.login_user,      name='login'),
    path('logout/',                views.logout_user,     name='logout'),
    path('token/refresh/',         TokenRefreshView.as_view(), name='token_refresh'),

    # ── Profile ───────────────────────────────────────────────────────────────
    path('profile/',               views.get_profile,    name='profile'),

    # ── Prescriptions ─────────────────────────────────────────────────────────
    path('upload/',                views.upload_prescription,       name='upload_prescription'),
    path('prescriptions/',         views.my_prescriptions,          name='my_prescriptions'),

    # ── Admin: Users ──────────────────────────────────────────────────────────
    path('admin/users/',                   views.all_users,          name='all_users'),
    path('admin/users/<int:pk>/toggle/',   views.toggle_user_status, name='toggle_user'),

    # ── Admin: Prescriptions ──────────────────────────────────────────────────
    path('admin/prescriptions/',           views.all_prescriptions,          name='all_prescriptions'),
    path('admin/prescriptions/<int:pk>/',  views.update_prescription_status, name='update_prescription'),

    # ── Admin: Stats ──────────────────────────────────────────────────────────
    path('admin/stats/',                   views.admin_stats,  name='admin_stats'),
]