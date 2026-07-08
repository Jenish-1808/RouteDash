from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from accounts.authentication import CustomJWTAuthentication
from routes.services.live_status_service import LiveStatusService

class LiveStatusView(APIView):

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, route_id):

        data = LiveStatusService.get_live_status(route_id)

        if not data:
            return Response(
                {"message": "Route not found"},
                status=404
            )

        return Response(data)