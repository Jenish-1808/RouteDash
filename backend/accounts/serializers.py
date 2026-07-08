from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken

from .services import UserService
from .user_sync import sync_django_user_from_profile

class UserRegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(min_length=6, write_only=True)
    full_name = serializers.CharField(max_length=255)
    role = serializers.ChoiceField(choices=['admin', 'driver'])

class UserLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

class UserResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    email = serializers.EmailField()
    full_name = serializers.CharField()
    role = serializers.CharField()
    is_available = serializers.BooleanField()
    availability_status = serializers.CharField(allow_null=True, required=False)
    current_lat = serializers.DecimalField(max_digits=10, decimal_places=8, allow_null=True)
    current_lng = serializers.DecimalField(max_digits=11, decimal_places=8, allow_null=True)
    is_active = serializers.BooleanField()
    created_at = serializers.DateTimeField()

class DriverListSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    full_name = serializers.CharField()
    email = serializers.EmailField()
    is_available = serializers.BooleanField()
    current_lat = serializers.DecimalField(max_digits=10, decimal_places=8, allow_null=True)
    current_lng = serializers.DecimalField(max_digits=11, decimal_places=8, allow_null=True)
    last_location_update = serializers.DateTimeField(allow_null=True)
    availability_status = serializers.CharField(allow_null=True, required=False)

class LocationUpdateSerializer(serializers.Serializer):
    lat = serializers.DecimalField(max_digits=10, decimal_places=8)
    lng = serializers.DecimalField(max_digits=11, decimal_places=8)


class CustomTokenRefreshSerializer(TokenRefreshSerializer):
    """Refresh tokens using PostgreSQL as source of truth for user existence."""

    def validate(self, attrs):
        refresh = RefreshToken(attrs["refresh"])
        user_id = refresh.payload.get("user_id") or refresh.payload.get(
            api_settings.USER_ID_CLAIM
        )

        if not user_id:
            raise InvalidToken("Token contained no recognizable user identification")

        try:
            custom_user = UserService.get_profile(user_id)
        except ValueError:
            raise InvalidToken("User not found")

        sync_django_user_from_profile(custom_user)
        return super().validate(attrs)