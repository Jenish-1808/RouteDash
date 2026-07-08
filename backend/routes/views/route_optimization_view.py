from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from accounts.authentication import CustomJWTAuthentication
from routes.services.route_service import RouteService
from routes.services.driver_simulation_service import DriverSimulationService
from routes.services.route_optimization_service import RouteOptimizationService


class RouteOptimizationView(APIView):

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, route_id):
        route = RouteService.get_route_by_id_service(route_id)
        if not route:
            return Response({"message": "Route not found"}, status=404)

        if route["status"] == "in_progress":
            simulation = DriverSimulationService.get_simulation_service(route_id)
            current_index = simulation["current_index"] if simulation else 0
            stored = RouteService.get_stored_route_geometry_service(route_id) or []

            trip_data = RouteOptimizationService.get_remaining_trip(route_id)
            remaining_geometry = trip_data["geometry"] if trip_data else []

            return Response({
                "geometry": stored,
                "remaining_geometry": remaining_geometry,
                "current_index": current_index,
                "distance_km": trip_data["distance_km"] if trip_data else 0,
                "duration_min": trip_data["duration_min"] if trip_data else 0,
                "remaining_points": len(remaining_geometry),
            })

        data = RouteService.get_route_optimization_service(route_id)
        RouteService.save_route_geometry_service(route_id, data["geometry"])
        data["current_index"] = 0
        data["remaining_geometry"] = data.get("geometry", [])
        return Response(data)
