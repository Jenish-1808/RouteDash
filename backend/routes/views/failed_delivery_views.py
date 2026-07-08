from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from accounts.authentication import CustomJWTAuthentication
from accounts.permission import IsAdminRole
from routes.services.stop_service import StopService

class FailedDeliveriesListView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        failed_deliveries = StopService.get_failed_deliveries_service()
        return Response(failed_deliveries)

class CreateRetryRouteView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request):
        stop_ids = request.data.get("stop_ids", [])
        if not stop_ids:
            return Response(
                {"message": "No stops provided"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
            
        result = StopService.create_retry_route_service(
            stop_ids=stop_ids,
            created_by=request.user.id
        )
        
        return Response(
            {
                "message": "Retry route processed successfully",
                "route_id": result["route_id"],
                "driver_assigned": result["driver_assigned"],
                "driver_id": result["driver_id"],
                "merged": result["merged"],
            },
            status=status.HTTP_201_CREATED
        )

class MarkPermanentlyFailedView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminRole]

    def put(self, request, stop_id):
        StopService.mark_stop_permanently_failed_service(stop_id)
        return Response({"message": "Stop marked as permanently failed"}, status=status.HTTP_200_OK)
