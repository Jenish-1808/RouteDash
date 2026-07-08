from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

# from accounts.authentication import CustomJWTAuthentication
from accounts.authentication import CustomJWTAuthentication
from routes.serializers.driver_location_serializer import DriverLocationSerializer
from accounts.service.user_service import UserService1


class UpdateDriverLocationView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.role != "driver":
            return Response(
                {"message": "Only drivers can update location"},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = DriverLocationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        UserService1.update_driver_location_service(
            user_id=request.user.id,
            lat=serializer.validated_data["lat"],
            lng=serializer.validated_data["lng"]
        )

        return Response(
            {"message": "Location updated"}, 
            status=status.HTTP_200_OK
        )

class DriverLocationView(APIView):

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, driver_id: int):
        location = UserService1.get_driver_location_service(driver_id)

        if not location:
            return Response(
                {"message": "Driver not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(location, status=status.HTTP_200_OK)