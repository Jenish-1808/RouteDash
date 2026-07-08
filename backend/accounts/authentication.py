from rest_framework_simplejwt.authentication import JWTAuthentication
from .services import UserService
from .user_sync import sync_django_user_from_profile


class CustomJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        user_id = validated_token.get("user_id")
        if not user_id:
            return None

        try:
            custom_user = UserService.get_profile(user_id)
            return sync_django_user_from_profile(custom_user)
        except Exception:
            return None
