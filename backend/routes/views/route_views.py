from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from accounts.permission import IsAdminRole
from routes.serializers.route_serializer import *
from routes.services.route_service import *

from rest_framework.permissions import IsAuthenticated
from accounts.authentication import CustomJWTAuthentication


class CreateRouteView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated , IsAdminRole]

    def post(self, request):
        serializer = CreateRouteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = RouteService.create_route_service(
            driver_id=serializer.validated_data.get("driver_id"),
            date=serializer.validated_data["date"],
            created_by=request.user.id
        )

        message = "Added to existing route" if result["is_existing"] else "Route created"

        return Response(
            {"message": message, "route_id": result["route_id"], "is_existing": result["is_existing"]},
            status=status.HTTP_201_CREATED
        )


class RouteDetailView(APIView):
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

        return Response(route)


class DeleteRouteView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated , IsAdminRole]

    def delete(self, request, route_id):
        route = RouteService.get_route_by_id_service(route_id)
        if not route:
            return Response({"message": "Route not found"}, status=status.HTTP_404_NOT_FOUND)
            
        if route["status"] == "in_progress":
            return Response({"message": "Cannot delete a route that is in progress"}, status=status.HTTP_400_BAD_REQUEST)

        RouteService.delete_route_service(route_id)
        
        return Response(
            {"message": "Route deleted"},
            status=status.HTTP_200_OK
        )
    
    

class RoutesListView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):

        page = max(1,int(request.GET.get("page", 1)))
        page_size = max(1,int(request.GET.get("page_size", 10)))
        status = request.GET.get("status")
        driver_id = request.GET.get("driver_id")

        if driver_id:
            driver_id = int(driver_id)
        else:
            driver_id = None

        if status == "":
            status = None

        routes = RouteService.get_all_routes_service(page=page, page_size=page_size, status=status, driver_id=driver_id)

        return Response(routes)

class RouteFilterDriversView(APIView):

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):

        drivers = RouteService.get_route_filter_drivers_service()

        return Response(drivers)

class UpdateRouteView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated , IsAdminRole]

    def put(self, request, route_id):
        route = RouteService.get_route_by_id_service(route_id)
        if not route:
            return Response({"message": "Route not found"}, status=status.HTTP_404_NOT_FOUND)
            
        if route["status"] == "in_progress":
            return Response({"message": "Cannot edit a route that is in progress"}, status=status.HTTP_400_BAD_REQUEST)

        serializer = UpdateRouteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        RouteService.update_route_service(
            route_id=route_id,
            driver_id=serializer.validated_data.get("driver_id"),
            date=serializer.validated_data["date"],
            updated_by=request.user.id
        )

        return Response({"message": "Route updated"})
    
class GetDriverRoutesView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]


    def get(self, request):
        if request.user.role == "driver":
            page = int(request.GET.get("page", 1))
            page_size = int(request.GET.get("page_size", 10))
            status = request.GET.get("status")

            if status == "":
                status = None

            routes = RouteService.get_driver_routes_service(
                driver_id=request.user.id,
                page=page,
                page_size=page_size,
                status=status,
            )
            return Response(routes)

class AssignDriverView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request, route_id):
        serializer = AssignDriverSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        route = RouteService.get_route_by_id_service(route_id)
        if not route:
            return Response({"message": "Route not found"}, status=status.HTTP_404_NOT_FOUND)

        if route["status"] == "in_progress":
            return Response(
                {"message": "Cannot assign driver while route is in progress"},
                status=status.HTTP_400_BAD_REQUEST
            )

        RouteService.assign_driver_service(
            route_id=route_id,
            driver_id=serializer.validated_data["driver_id"]
        )

        return Response({"message": "Driver assigned successfully"})

class SmartDriverAssignmentView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request, route_id):
        recommendations = RouteService.get_smart_driver_recommendations(route_id)
        return Response(recommendations)
