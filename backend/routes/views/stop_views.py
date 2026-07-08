from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from accounts.permission import IsAdminRole
from routes.serializers.stop_serializer import *
from routes.services.stop_service import *
from routes.services.route_service import RouteService
from routes.services.driver_simulation_service import DriverSimulationService
from rest_framework.permissions import IsAuthenticated
from accounts.authentication import CustomJWTAuthentication


class CreateStopView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated , IsAdminRole]

    def post(self, request):
        serializer = CreateStopSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        route_id = serializer.validated_data["route_id"]
        route = RouteService.get_route_by_id_service(route_id)
        if not route:
            return Response(
                {"message": "Route not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        if route["status"] == "in_progress":
            return Response(
                {"message": "Cannot add stops after route has started"},
                status=status.HTTP_400_BAD_REQUEST
            )

        stop_id = StopService.create_stop_service(
            route_id=serializer.validated_data["route_id"],
            address=serializer.validated_data["address"],
            contact_name=serializer.validated_data.get("contact_name"),
            package_id=serializer.validated_data.get("package_id"),
            package_description=serializer.validated_data.get("package_description"),
            priority=serializer.validated_data.get("priority")
        )

        return Response(
            {"message": "Stop created", "stop_id": stop_id},
            status=status.HTTP_201_CREATED
        )
    
class RouteStopsView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, route_id):
        route = RouteService.get_route_by_id_service(route_id)
        if not route:
            return Response(
                {"message": "Route not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        if request.user.role == "driver" and route["driver_id"] != request.user.id:
            return Response(
                {"message": "This route is assigned to another driver"},
                status=status.HTTP_403_FORBIDDEN
            )

        stops = StopService.get_route_stops_service(route_id)
        return Response(stops)


class StopDetailView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated , IsAdminRole]

    def get(self, request, stop_id):
        stop = StopService.get_stop_by_id_service(stop_id)
        

        if not stop:
            return Response(
                {"error": "Stop not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(stop)

class DeleteStopView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated , IsAdminRole]

    def delete(self, request, stop_id):
        stop = StopService.get_stop_by_id_service(stop_id)
        if not stop:
            return Response(
                {"message": "Stop not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        route = RouteService.get_route_by_id_service(stop["route_id"])
        if route and route["status"] == "in_progress":
            return Response(
                {"message": "Cannot delete stops while route is in progress"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if DriverSimulationService.is_stop_active(stop["route_id"], stop_id):
            return Response(
                {"message": "Cannot delete active stop"},
                status=status.HTTP_400_BAD_REQUEST
            )

        StopService.delete_stop_service(stop_id)

        return Response(
            {"message": "Stop deleted"},
            status=status.HTTP_204_NO_CONTENT
        )
    
class UpdateStopView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated , IsAdminRole]

    def put(self, request, stop_id):
        serializer = UpdateStopSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        stop = StopService.get_stop_by_id_service(stop_id)
        if not stop:
            return Response(
                {"message": "Stop not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        route = RouteService.get_route_by_id_service(stop["route_id"])
        if route and route["status"] == "in_progress":
            return Response(
                {"message": "Cannot edit stops while route is in progress"},
                status=status.HTTP_400_BAD_REQUEST
            )

        StopService.update_stop_service(
            stop_id=stop_id,
            address=serializer.validated_data["address"],
            contact_name=serializer.validated_data.get("contact_name", ""),
            package_id=serializer.validated_data.get("package_id", ""),
            package_description=serializer.validated_data.get("package_description", ""),
            priority=serializer.validated_data.get("priority", 3),
            updated_by=request.user.id
        )

        return Response({"message": "Stop updated"})
    

class UpdateStopStatusView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def patch(self, request, stop_id):
        if request.user.role != "driver":
            return Response(
                {"message": "Only drivers can update stop status"},
                status=status.HTTP_403_FORBIDDEN
            )

        stop = StopService.get_stop_by_id_service(stop_id)
        if not stop:
            return Response(
                {"message": "Stop not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        route = RouteService.get_route_by_id_service(stop["route_id"])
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

        if route["status"] != "in_progress":
            return Response(
                {"message": "Cannot update stop status because the route is not in progress"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if stop["status"] != "pending":
            return Response(
                {"message": "Only pending stops can be updated"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not DriverSimulationService.can_confirm_delivery(stop["route_id"], stop_id):
            return Response(
                {"message": "This stop is not the active delivery stop"},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = UpdateStopStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        StopService.update_stop_status_service(
            stop_id=stop_id,
            status=serializer.validated_data["status"],
            failure_reason = serializer.validated_data.get("failure_reason")
        )

        DriverSimulationService.resume_simulation_service(stop["route_id"])

        from routes.services.route_optimization_service import RouteOptimizationService
        RouteOptimizationService.rebuild_route(stop["route_id"])

        return Response({"message": "Stop status updated"})
