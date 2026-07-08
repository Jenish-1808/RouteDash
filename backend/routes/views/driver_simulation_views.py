from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from accounts.authentication import CustomJWTAuthentication
from routes.services.driver_simulation_service import DriverSimulationService
from routes.services.route_service import RouteService


class SimulateDriverMovementView(APIView):

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, route_id):
        route = RouteService.get_route_by_id_service(route_id)
        if not route:
            return Response(
                {"message": "Route not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        if request.user.role == "driver" and route["driver_id"] != request.user.id:
            return Response(
                {"message": "This route is assigned to another driver"},
                status=status.HTTP_403_FORBIDDEN,
            )

        if route["status"] != "in_progress":
            return Response(
                {"message": "Route is not in progress"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        result = DriverSimulationService.move_driver(route_id)

        if result is False:
            return Response(
                {"message": "Simulation failed"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if isinstance(result, dict) and result.get("message") and not result.get("completed"):
            return Response(result, status=status.HTTP_400_BAD_REQUEST)

        return Response(result if isinstance(result, dict) else {"moved": True})
