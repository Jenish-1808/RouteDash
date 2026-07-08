from django.db import connection
from routes.services.stop_service import StopService
from routes.services.osrm_service import OSRMService
import json
import math
#from routes.services.route_optimization_service import RouteOptimizationService


class RouteService:

    @staticmethod
    def create_route_service(driver_id, date, created_by, skip_balancing=False):
        from routes.services.route_optimization_service import RouteOptimizationService

        MAX_STOPS_PER_ROUTE = 10  # Maximum stops before creating new route

        # Route balancing: Check if there are existing planned routes for the same day
        # Skip balancing for auto-routing to ensure proper route creation
        if not skip_balancing:
            with connection.cursor() as cursor:
                if driver_id:
                    # Check if this driver has a planned route for the same day with capacity
                    cursor.execute("""
                        SELECT id, (
                            SELECT COUNT(*)
                            FROM stops
                            WHERE route_id = routes.id AND record_status = 'A'
                        ) as stop_count
                        FROM routes
                        WHERE driver_id = %s
                          AND status = 'planned'
                          AND record_status = 'A'
                          AND date = %s
                        ORDER BY stop_count ASC
                        LIMIT 1
                    """, [driver_id, date])
                    row = cursor.fetchone()

                    if row:
                        existing_route_id = row[0]
                        existing_stop_count = row[1]
                        # Only return existing route if it has capacity
                        if existing_stop_count < MAX_STOPS_PER_ROUTE:
                            return {"route_id": existing_route_id, "is_existing": True}
                else:
                    # Smart assign: Find the best existing planned route across all drivers
                    cursor.execute("""
                        SELECT id, driver_id, (
                            SELECT COUNT(*)
                            FROM stops
                            WHERE route_id = routes.id AND record_status = 'A'
                        ) as stop_count
                        FROM routes
                        WHERE status = 'planned'
                          AND record_status = 'A'
                          AND date = %s
                        ORDER BY stop_count ASC
                        LIMIT 1
                    """, [date])
                    row = cursor.fetchone()

                    if row:
                        existing_route_id = row[0]
                        existing_driver_id = row[1]
                        existing_stop_count = row[2]
                        # Only return existing route if it has capacity
                        if existing_stop_count < MAX_STOPS_PER_ROUTE:
                            return {"route_id": existing_route_id, "is_existing": True}

        # No existing planned route with capacity found, create a new route
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT create_route_function(%s, %s, %s)",
                [driver_id, date, created_by]
            )
            route_id = cursor.fetchone()[0]
        return {"route_id": route_id, "is_existing": False}

    @staticmethod
    def get_route_by_id_service(route_id):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM get_route_by_id_function(%s)",
                [route_id]
            )
            row = cursor.fetchone()

        if not row:
            return None

        return {
            "id": row[0],
            "driver_id": row[1],
            "full_name": row[2],
            "date": row[3],
            "status": row[4]
        }

    @staticmethod
    def delete_route_service(route_id):
        with connection.cursor() as cursor:
            # Revert any retried stops using the exact lineage link
            cursor.execute("""
                UPDATE stops
                SET retry_status = 'pending'
                WHERE id IN (
                    SELECT original_failed_stop_id 
                    FROM stops 
                    WHERE route_id = %s AND original_failed_stop_id IS NOT NULL
                )
            """, [route_id])
            
            cursor.execute(
                "SELECT delete_route_function(%s)",
                [route_id]
            )
        return True
    

    @staticmethod
    def get_all_routes_service(page ,page_size ,status=None ,driver_id=None,):
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM get_routes_list_function(%s,%s,%s,%s)" , [page , page_size , status , driver_id])
            rows = cursor.fetchall()

        routes = []
        total_records = 0
        for row in rows:
            total_records = row[5]
            routes.append({
                "id": row[0],
                "full_name": row[1],
                "total_stops": row[2],
                "date": row[3],
                "status": row[4]
            })

            total_pages = (math.ceil(total_records/page_size) if total_records > 0 else 0)


        return {
            "routes": routes,
            "current_page": page,
            "page_size": page_size,
            "total_records": total_records,
            "total_pages": total_pages,
        }
    
    @staticmethod
    def get_route_filter_drivers_service():

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT *
                FROM get_route_filter_drivers_function()
                """
            )

            rows = cursor.fetchall()

        drivers = []

        for row in rows:

            drivers.append({
                "id": row[0],
                "full_name": row[1]
            })

        return drivers

    @staticmethod
    def update_route_service(route_id, driver_id, date, updated_by):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT update_route_function(%s, %s, %s, %s)",
                [route_id, driver_id, date, updated_by]
            )
        return True

    @staticmethod
    def assign_driver_service(route_id, driver_id):
        from routes.services.route_optimization_service import RouteOptimizationService
        with connection.cursor() as cursor:
            
            cursor.execute("""
                SELECT id, (
                    SELECT COUNT(*)
                    FROM stops
                    WHERE route_id = routes.id AND record_status = 'A'
                ) as stop_count
                FROM routes
                WHERE driver_id = %s
                  AND status = 'planned'
                  AND record_status = 'A'
                  AND id != %s
                  AND date >= CURRENT_DATE
                ORDER BY stop_count ASC, date ASC
                LIMIT 1
            """, [driver_id, route_id])
            row = cursor.fetchone()

            if row:
                existing_route_id = row[0]
                # Merge current route stops into existing route
                cursor.execute("UPDATE stops SET route_id = %s WHERE route_id = %s", [existing_route_id, route_id])

                # Delete the current route since it's empty now
                cursor.execute("DELETE FROM routes WHERE id = %s", [route_id])

                # Rebuild the existing route with the merged stops
                RouteOptimizationService.rebuild_route(existing_route_id)

                return existing_route_id  
            else:
                cursor.execute(
                    "UPDATE routes SET driver_id = %s, updated_at = NOW() WHERE id = %s",
                    [driver_id, route_id]
                )
                RouteOptimizationService.rebuild_route(route_id)
                return route_id

    @staticmethod
    def get_smart_driver_recommendations(route_id):
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM get_driver_recommendations(%s)", [route_id])
            rows = cursor.fetchall()

        recommendations = []
        for row in rows:
            recommendations.append({
                "driver_id": row[0],
                "full_name": row[1],
                "availability_status": row[2],
                "distance_km": float(row[3]) if row[3] is not None else None,
                "pending_stops": row[4],
                "score": float(row[5]) if row[5] is not None else 0,
                "active_routes": row[6] if len(row) > 6 else 0,
                "today_completed": row[7] if len(row) > 7 else 0,
                "today_failed": row[8] if len(row) > 8 else 0,
                "completion_rate": float(row[9]) if len(row) > 9 and row[9] is not None else None,
                "is_same_warehouse": row[10] if len(row) > 10 else False,
            })
        return recommendations
    
    @staticmethod
    def update_route_status_service(route_id, status):
        from accounts.service.user_service import UserService1
        with connection.cursor() as cursor:
            if status == "in_progress":
                cursor.execute("SELECT driver_id, warehouse_id FROM routes WHERE id = %s", [route_id])
                row = cursor.fetchone()
                if row:
                    driver_id = row[0]
                    warehouse_id = row[1] if len(row) > 1 else None
                    cursor.execute(
                        """
                        SELECT COUNT(*)
                        FROM routes
                        WHERE driver_id = %s
                          AND status = 'in_progress'
                          AND id <> %s
                          AND record_status = 'A'
                        """,
                        [driver_id, route_id]
                    )
                    count = cursor.fetchone()[0]
                    if count > 0:
                        raise ValueError("Driver already has an active route in progress")
                    
                    if driver_id:
                        UserService1.update_driver_availability_service(driver_id, "on_route")

                        # Teleport driver to nearest warehouse to start the route
                        wh_lat, wh_lng = None, None
                        if warehouse_id:
                            cursor.execute("SELECT lat, lng FROM warehouses WHERE id = %s", [warehouse_id])
                            wh = cursor.fetchone()
                            if wh:
                                wh_lat, wh_lng = wh[0], wh[1]
                        
                        if not wh_lat or not wh_lng:
                            cursor.execute(
                                "SELECT lat, lng FROM stops WHERE route_id = %s AND status = 'pending' AND record_status = 'A' ORDER BY COALESCE(optimization_order, 999999), priority LIMIT 1",
                                [route_id]
                            )
                            stop_pos = cursor.fetchone()
                            if stop_pos:
                                cursor.execute("SELECT find_nearest_warehouse_function(%s, %s)", [stop_pos[0], stop_pos[1]])
                                nearest_wh_id = cursor.fetchone()
                                if nearest_wh_id and nearest_wh_id[0]:
                                    cursor.execute("SELECT lat, lng FROM warehouses WHERE id = %s", [nearest_wh_id[0]])
                                    wh2 = cursor.fetchone()
                                    if wh2:
                                        wh_lat, wh_lng = wh2[0], wh2[1]
                        
                        if wh_lat is not None and wh_lng is not None:
                            UserService1.update_driver_location_service(driver_id, float(wh_lat), float(wh_lng))

            if status in ["completed", "cancelled"]:
                cursor.execute("SELECT driver_id FROM routes WHERE id = %s", [route_id])
                row = cursor.fetchone()
                if row and row[0]:
                    UserService1.update_driver_availability_service(row[0], "available")

            cursor.execute(
                """
                SELECT update_route_status_function(%s,%s)
                """,[route_id,status])
        return True

    @staticmethod
    def get_driver_routes_service(driver_id , page , page_size , status=None):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM get_driver_routes_function(%s , %s , %s , %s)",
                [driver_id , page , page_size , status]
            )
            rows = cursor.fetchall()

        routes = []
        total_records = 0

        for row in rows:
            total_records = row[5]

            routes.append({
                "id": row[0],
                "full_name": row[1],
                "total_stops": row[2],
                "date": row[3],
                "status": row[4],
            })

        total_pages = (
            math.ceil(total_records / page_size)
            if total_records > 0
            else 0
        )

        return {
            "routes": routes,
            "current_page": page,
            "page_size": page_size,
            "total_records": total_records,
            "total_pages": total_pages,
        }
    
    @staticmethod
    def get_route_optimization_service(route_id):
        from routes.services.route_optimization_service import RouteOptimizationService
        from routes.services.driver_simulation_service import DriverSimulationService

        route = RouteService.get_route_by_id_service(route_id)
        pending = RouteOptimizationService.get_pending_stops(route_id)
        driver_pos = RouteOptimizationService.get_driver_start_position(route_id)

        if not driver_pos or len(pending) == 0:
            return {
                "distance_km": 0,
                "duration_min": 0,
                "geometry": [],
                "current_index": 0,
            }

        res = RouteOptimizationService.rebuild_route(route_id)
        geometry = RouteService.get_stored_route_geometry_service(route_id) or []
        simulation = DriverSimulationService.get_simulation_service(route_id)

        return {
            "distance_km": res.get("distance_km", 0),
            "duration_min": res.get("duration_min", 0),
            "geometry": geometry,
            "current_index": simulation["current_index"] if simulation else 0,
        }
    

    @staticmethod
    def get_stored_route_geometry_service(route_id):
        from routes.services.driver_simulation_service import DriverSimulationService
        return DriverSimulationService.get_route_geometry(route_id)

    @staticmethod
    def save_route_geometry_service(route_id, geometry):

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT save_route_geometry_function(
                    %s,
                    %s::jsonb
                )
                """,
                [
                    route_id,
                    json.dumps(geometry)
                ]
            )
            
            if geometry:
                with connection.cursor() as inner:
                    inner.execute(
                        """
                        SELECT id, lat, lng, optimization_order
                        FROM stops
                        WHERE route_id = %s AND record_status = 'A'
                        ORDER BY COALESCE(optimization_order,999999)
                        """,
                        [route_id],
                    )
                    stop_rows = inner.fetchall()

                prev_index = 0
                for stop_id, lat, lng, _order in stop_rows:
                    min_dist = float("inf")
                    closest_idx = prev_index
                    for idx in range(prev_index, len(geometry)):
                        pt = geometry[idx]
                        dist = abs(pt[1] - float(lat)) + abs(pt[0] - float(lng))
                        if dist < min_dist:
                            min_dist = dist
                            closest_idx = idx
                    prev_index = closest_idx
                    cursor.execute(
                        """
                        UPDATE stops
                        SET geometry_index = %s
                        WHERE id = %s
                        """,
                        [closest_idx, stop_id],
                    )

        return True


    