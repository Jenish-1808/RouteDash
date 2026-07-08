from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from accounts.authentication import CustomJWTAuthentication
from accounts.permission import IsAdminRole
from routes.services.auto_routing_service import AutoRoutingService

class AutoRoutingView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request):
        deliveries = request.data.get("deliveries", [])
        driver_ids = request.data.get("driver_ids", [])

        if not deliveries or not driver_ids:
            return Response(
                {"message": "Deliveries and driver_ids are required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        result = AutoRoutingService.generate_auto_routes_service(
            deliveries=deliveries,
            driver_ids=driver_ids,
            created_by=request.user.id
        )

        return Response(result, status=status.HTTP_201_CREATED)
