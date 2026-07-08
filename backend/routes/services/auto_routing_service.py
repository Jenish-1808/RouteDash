from routes.services.route_merge_service import RouteMergeService


class AutoRoutingService:
    @staticmethod
    def generate_auto_routes_service(deliveries, driver_ids, created_by):
        """
        deliveries: list of dicts with {address, contact_name, priority, ...}
        driver_ids: list of integer driver ids

        Delegates entirely to RouteMergeService which:
        1. Geocodes all deliveries + finds nearest warehouse
        2. Groups deliveries by warehouse
        3. For each group: scores existing planned routes via OSRM
        4. Merges into highest-scoring route OR creates a new one
        5. Runs OR-Tools optimization on affected routes
        """
        if not driver_ids or not deliveries:
            return {"message": "Drivers and deliveries are required"}

        return RouteMergeService.merge_or_create_routes(deliveries, driver_ids, created_by)
