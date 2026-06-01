# users/serializers.py  ← FIXED VERSION
# Changes: Fixed PrescriptionSerializer missing import

from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Prescription

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model  = User
        # Exclude password from API responses — never send it
        fields = ['id', 'email', 'username', 'role', 'phone', 'address',
                  'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class PrescriptionSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model  = Prescription
        fields = ['id', 'user', 'username', 'file', 'status', 'notes', 'uploaded_at']
        read_only_fields = ['id', 'uploaded_at', 'user']