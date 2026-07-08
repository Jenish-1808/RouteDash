from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenRefreshView

from .services import UserService
from .serializers import (
    UserRegisterSerializer, UserLoginSerializer, UserResponseSerializer,
    DriverListSerializer, LocationUpdateSerializer, CustomTokenRefreshSerializer
)

class RegisterView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = UserRegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        
        try:
            result = UserService.register_user(serializer.validated_data)
            return Response(result, status=201)
        except ValueError as e:
            return Response({"error": str(e)}, status=400)

class LoginView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        
        try:
            result = UserService.login_user(
                serializer.validated_data['email'],
                serializer.validated_data['password']
            )
            return Response(result, status=200)
        except ValueError as e:
            return Response({"error": str(e)}, status=401)

class ProfileView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Get user_id from token
        user_id = request.user.id
        
        try:
            user = UserService.get_profile(user_id)
            serializer = UserResponseSerializer(user)
            return Response(serializer.data)
        except ValueError as e:
            return Response({"error": str(e)}, status=404)

class DriversListView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        drivers = UserService.get_all_drivers()
        serializer = DriverListSerializer(drivers, many=True)
        return Response(serializer.data)

class UpdateLocationView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        if request.user.role != 'driver':
            return Response(
                {"error": "Only drivers can update location"},
                status=403
            )
        serializer = LocationUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        
        result = UserService.update_location(
            request.user.id,
            serializer.validated_data['lat'],
            serializer.validated_data['lng']
        )
        return Response(result)

class CustomTokenRefreshView(TokenRefreshView):
    serializer_class = CustomTokenRefreshSerializer