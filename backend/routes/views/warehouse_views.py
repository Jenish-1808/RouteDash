from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from accounts.authentication import CustomJWTAuthentication
from accounts.permission import IsAdminRole
from routes.services.warehouse_service import WarehouseService
from routes.services.geocoding_service import GeocodingService

class WarehouseListView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        warehouses = WarehouseService.get_all_warehouses_service()
        return Response(warehouses)

    def post(self, request):
        if request.user.role != "admin":
            return Response(status=status.HTTP_403_FORBIDDEN)
            
        data = request.data
        name = data.get("name")
        address = data.get("address")
        
        if not name or not address:
            return Response({"message": "Name and address are required"}, status=status.HTTP_400_BAD_REQUEST)
            
        coords = GeocodingService.geocode_address(address)
        if not coords:
            return Response({"message": "Could not geocode the given address"}, status=status.HTTP_400_BAD_REQUEST)
            
        warehouse_id = WarehouseService.create_warehouse_service(
            name=name,
            address=address,
            lat=coords["lat"],
            lng=coords["lng"]
        )
        return Response({"message": "Warehouse created", "id": warehouse_id}, status=status.HTTP_201_CREATED)

class WarehouseDetailView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminRole]

    def delete(self, request, warehouse_id):
        WarehouseService.delete_warehouse_service(warehouse_id)
        return Response({"message": "Warehouse deleted"}, status=status.HTTP_200_OK)

    def put(self, request, warehouse_id):
        data = request.data
        name = data.get("name")
        address = data.get("address")
        
        if not name or not address:
            return Response({"message": "Name and address are required"}, status=status.HTTP_400_BAD_REQUEST)
            
        coords = GeocodingService.geocode_address(address)
        if not coords:
            return Response({"message": "Could not geocode the given address"}, status=status.HTTP_400_BAD_REQUEST)
            
        WarehouseService.update_warehouse_service(
            warehouse_id=warehouse_id,
            name=name,
            address=address,
            lat=coords["lat"],
            lng=coords["lng"]
        )
        return Response({"message": "Warehouse updated"}, status=status.HTTP_200_OK)
