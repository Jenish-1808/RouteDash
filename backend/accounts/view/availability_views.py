from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from accounts.authentication import CustomJWTAuthentication
from accounts.serializer.availability_serializer import DriverAvailabilitySerializer
from accounts.service.user_service import UserService1


class UpdateAvailabilityView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def put(self, request):
        if request.user.role != "driver":
            return Response(
                {"message": "Only drivers can update availability"},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = DriverAvailabilitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        UserService1.update_driver_availability_service(
            driver_id=request.user.id,
            status=serializer.validated_data["availability_status"],
        )

        return Response(
            {"message": "Availability updated"}, 
            status=status.HTTP_200_OK
        )