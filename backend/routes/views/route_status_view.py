from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from accounts.authentication import CustomJWTAuthentication
from routes.serializers.route_status_serializer import RouteStatusSerializer
from routes.services.route_service import RouteService
from routes.services.stop_service import StopService
from accounts.permission import IsAdminRole
from routes.services.driver_simulation_service import DriverSimulationService

class UpdateRouteStatusView(APIView):

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def put(self, request, route_id):
        if request.user.role != "driver":
            return Response(
                {"message": "Only drivers can start routes"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        stop_count = StopService.get_route_stop_count_service(route_id)

        if stop_count == 0:
            return Response(
                {
                    "message": "Cannot start route. No stops assigned."
                },
                status=400
            )

        route = RouteService.get_route_by_id_service(route_id)
        if not route:
            return Response(
                {"message": "Route not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        if route["driver_id"] != request.user.id:
            return Response(
                {"message": "This route is assigned to another driver"},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = RouteStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]

        if new_status != "in_progress":
            return Response(
                {"message": "Drivers can only start the route"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if route["status"] != "planned":
            return Response(
                {"message": "Only planned routes can be started"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            RouteService.update_route_status_service(route_id, new_status)
        except ValueError as e:
            return Response(
                {"message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        from routes.services.route_optimization_service import RouteOptimizationService
        rebuild = RouteOptimizationService.rebuild_route(route_id)

        if not rebuild.get("rebuilt") and not rebuild.get("completed"):
            stored = RouteService.get_stored_route_geometry_service(route_id)
            if not stored:
                return Response(
                    {"message": rebuild.get("message", "Unable to build route geometry. Ensure driver location and stops are set.")},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        DriverSimulationService.create_simulation_service(route_id)
        arrival = DriverSimulationService.check_immediate_stop_arrival(route_id)

        response_data = {
            "message": "Route status updated",
            "geometry_saved": True,
            "rebuild": rebuild,
        }
        if arrival:
            response_data["reached_stop"] = True
            response_data["stop_id"] = arrival.get("stop_id")

        return Response(response_data)