 # users/models.py  ← FULLY FIXED VERSION
# Changes made:
#   1. Removed the duplicate class definition (was defined twice!)
#   2. Extended AbstractBaseUser + PermissionsMixin (required for JWT to work)
#   3. Added UserManager (required by AbstractBaseUser)
#   4. Fixed Prescription.user to reference the correct User model

from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin


# ── USER MANAGER ──────────────────────────────────────────────────────────────
# Django requires a custom manager when you use a custom User model
class UserManager(BaseUserManager):

    def create_user(self, email, username, password=None, **extra_fields):
        if not email:
            raise ValueError('Email is required')
        email = self.normalize_email(email)
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)   # Hashes the password automatically
        user.save(using=self._db)
        return user

    def create_superuser(self, email, username, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'admin')
        return self.create_user(email, username, password, **extra_fields)


# ── USER MODEL ────────────────────────────────────────────────────────────────
class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User for MediLink.
    Uses email as the login field instead of username.
    AbstractBaseUser gives us: password hashing, last_login, is_active
    PermissionsMixin gives us: is_superuser, groups, user_permissions
    """

    ROLE_CHOICES = (
        ('user',      'User'),       # Patient / customer
        ('admin',     'Admin'),
        ('pharmacy',  'Pharmacy'),   # Pharmacist
        ('delivery',  'Delivery'),   # Delivery rider
    )

    email    = models.EmailField(unique=True)
    username = models.CharField(max_length=100)
    role     = models.CharField(max_length=20, choices=ROLE_CHOICES, default='user')
    phone    = models.CharField(max_length=20, blank=True, null=True)
    address  = models.TextField(blank=True, null=True)

    # Required by Django admin
    is_active = models.BooleanField(default=True)
    is_staff  = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    # Login with email instead of username
    USERNAME_FIELD  = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        db_table = 'users'

    def __str__(self):
        return f"{self.username} ({self.email})"


# ── PRESCRIPTION MODEL ────────────────────────────────────────────────────────
class Prescription(models.Model):
    # ForeignKey links each prescription to the user who uploaded it
    user      = models.ForeignKey(User, on_delete=models.CASCADE, related_name='prescriptions')
    file      = models.FileField(upload_to='prescriptions/')
    status    = models.CharField(
        max_length=20,
        choices=[('pending','Pending'), ('approved','Approved'), ('rejected','Rejected')],
        default='pending'
    )
    notes     = models.TextField(blank=True, null=True)  # Pharmacist notes
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'prescriptions'

    def __str__(self):
        return f"Prescription #{self.id} by {self.user.username}"