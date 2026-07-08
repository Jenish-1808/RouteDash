from routes.services.geocoding_service import GeocodingService
from django.db import connection , transaction
# from routes.services.route_optimization_service import RouteOptimizationService

class StopService:

    @staticmethod
    def create_stop_service(route_id, address, contact_name, package_id, package_description, priority, skip_rebuild=False):
        from routes.services.route_optimization_service import RouteOptimizationService
        coordinates = (GeocodingService.geocode_address(address))
        if not coordinates:
            raise Exception("Unable to geocode address")

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT create_stop_function(%s, %s, %s , %s ,%s, %s, %s, %s)",
                [route_id, address, coordinates["lat"],coordinates["lng"], contact_name, package_id, package_description, priority]
            )
            stop_id = cursor.fetchone()[0]

            if not skip_rebuild:
                RouteOptimizationService.rebuild_route(route_id)

        return stop_id

    @staticmethod
    def get_stop_by_id_service(stop_id):
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM get_stop_by_id_function(%s)", [stop_id])
            row = cursor.fetchone()

        if not row:
            return None

        return {
            "id": row[0],
            "route_id": row[1],
            "address": row[2],
            "contact_name": row[3],
            "package_id": row[4],
            "package_description": row[5],
            "priority": row[6],
            "status": row[7],
        }

    @staticmethod
    def get_route_stops_service(route_id):
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM get_route_stops_function(%s)", [route_id])
            rows = cursor.fetchall()

        from routes.services.driver_simulation_service import DriverSimulationService

        stops = []
        for row in rows:
            stop_id = row[0]
            status = row[7]
            geom_idx = row[8]
            optimization_order = row[9] if len(row) > 9 else None

            is_active = DriverSimulationService.is_stop_active(route_id, stop_id)
                
            stops.append({
                "id": stop_id,
                "address": row[1],
                "lat": float(row[2]),
                "lng": float(row[3]),
                "contact_name": row[4],
                "package_id": row[5],
                "priority": row[6],
                "optimization_order" : optimization_order,
                "status": status,
                "geometry_index": geom_idx,
                "is_active": is_active
            })
        return stops

    @staticmethod
    def delete_stop_service(stop_id):
        from routes.services.route_optimization_service import RouteOptimizationService

        with connection.cursor() as cursor:
            cursor.execute("SELECT route_id FROM stops WHERE id = %s", [stop_id])
            row = cursor.fetchone()
            if not row:
                return True
            route_id = row[0]

            RouteOptimizationService.clear_active_stop_if_deleted(route_id, stop_id)
            cursor.execute("SELECT delete_stop_function(%s)", [stop_id])

        RouteOptimizationService.rebuild_route(route_id)
        return True
    
    @staticmethod
    def update_stop_service(stop_id, address, contact_name, package_id, package_description, priority , updated_by):
        from routes.services.route_optimization_service import RouteOptimizationService
        coordinates = (GeocodingService.geocode_address(address))
        if not coordinates:
            raise Exception("Unable to geocode address")

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT update_stop_function(%s, %s, %s,%s,%s, %s, %s, %s, %s)",
                [stop_id, address, coordinates['lat'] , coordinates['lng'] , contact_name, package_id, package_description, priority, updated_by]
            )

            cursor.execute("""
                SELECT route_id  from stops WHERE id = %s
            """ , [stop_id])

            route_id = cursor.fetchone()[0]

            RouteOptimizationService.rebuild_route(route_id) 

        return True
    
    @staticmethod
    def update_stop_status_service(stop_id, status , failure_reason):
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT update_stop_status_function(%s, %s, %s)
                    """,
                    [stop_id, status , failure_reason]
                )
                

                cursor.execute(
                    """
                    SELECT route_id
                    FROM stops
                    WHERE id = %s
                    """,[stop_id])

                route_id = cursor.fetchone()[0]
                cursor.execute(
                    """
                    SELECT get_pending_stop_count_function(%s)
                    """,
                    [route_id]
                )

                pending_count = cursor.fetchone()[0]
                if pending_count == 0:
                    cursor.execute(
                        "SELECT driver_id FROM routes WHERE id = %s",
                        [route_id]
                    )
                    row_driver = cursor.fetchone()
                    if row_driver and row_driver[0]:
                        from accounts.service.user_service import UserService1
                        UserService1.update_driver_availability_service(row_driver[0], "available")

                    cursor.execute(
                        """
                        SELECT update_route_status_function(%s,%s)
                        """,
                        [route_id, "completed"]
                    )
            return True

    @staticmethod
    def get_failed_deliveries_service():
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM get_failed_deliveries()")
            rows = cursor.fetchall()
            
        return [
            {
                "id": r[0],
                "route_id": r[1],
                "address": r[2],
                "contact_name": r[3],
                "package_id": r[4],
                "priority": r[5],
                "failed_at": r[6],
                "retry_status": r[7],
                "driver_name": r[8],
                "failure_reason": r[9],
                "retry_count": r[10],
                "review_status": r[11],
            } for r in rows
        ]

    @staticmethod
    def mark_stop_permanently_failed_service(stop_id):
        with connection.cursor() as cursor:
            cursor.execute("SELECT mark_stop_permanently_failed(%s)", [stop_id])
        return True

    @staticmethod
    def create_retry_route_service(stop_ids, created_by):
        from routes.services.route_service import RouteService
        from routes.services.route_optimization_service import RouteOptimizationService
        with connection.cursor() as cursor:
            # Step 1: Create a temporary route with the retried stops
            cursor.execute("SELECT create_retry_route_from_failed(%s, %s)", [stop_ids, created_by])
            temp_route_id = cursor.fetchone()[0]

        # Step 2: Find best driver using Enterprise scoring
        recommendations = RouteService.get_smart_driver_recommendations(temp_route_id)

        if not recommendations:
            return {
                "route_id": temp_route_id,
                "driver_assigned": False,
                "driver_id": None,
                "merged": False
            }

        best_driver = recommendations[0]['driver_id']

        # Step 3: Check if this driver has ANY planned route (not just tomorrow)
        # Check for planned routes with fewer stops that can accommodate the new stops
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
                  AND date >= CURRENT_DATE
                ORDER BY stop_count ASC, date ASC
                LIMIT 1
            """, [best_driver])
            row = cursor.fetchone()

            if row:
                existing_route_id = row[0]
                existing_stop_count = row[1]

                # Step 4a: Merge stops into existing route
                cursor.execute("UPDATE stops SET route_id = %s WHERE route_id = %s", [existing_route_id, temp_route_id])

                # Delete the temporary route since it's empty now
                cursor.execute("DELETE FROM routes WHERE id = %s", [temp_route_id])

                # Rebuild the existing route with the new stops
                RouteOptimizationService.rebuild_route(existing_route_id)

                return {
                    "route_id": existing_route_id,
                    "driver_assigned": True,
                    "driver_id": best_driver,
                    "merged": True
                }
            else:
                # Step 4b: No existing planned route, so assign driver to the temp route and keep it
                RouteService.assign_driver_service(temp_route_id, best_driver)

                return {
                    "route_id": temp_route_id,
                    "driver_assigned": True,
                    "driver_id": best_driver,
                    "merged": False
                }
            

    @staticmethod
    def get_route_stop_count_service(route_id):

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM stops
                WHERE route_id = %s
                  AND record_status = 'A'
                """,
                [route_id]
            )

            return cursor.fetchone()[0]
        
    @staticmethod
    def get_route_stops_for_osrm(route_id):

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT * 
                FROM get_route_stops_function(%s)
                """,
                [route_id]
            )

            rows = cursor.fetchall()

        stops = []

        for row in rows:
            stops.append({
                "lat": float(row[2]),
                "lng": float(row[3]),
                "priority": row[6]
            })

        return stops
    
    @staticmethod
    def get_pending_stops(route_id):

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT id, lat, lng
                FROM stops
                WHERE route_id = %s
                  AND status = 'pending'
                  AND record_status = 'A'
                ORDER BY priority
                """,
                [route_id]
            )

            rows = cursor.fetchall()

        return rows