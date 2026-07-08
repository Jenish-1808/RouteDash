from django.db import connection, transaction
import json
import math
from accounts.service.user_service import UserService1

STOP_REACH_RADIUS_M = 80


class DriverSimulationService:

    @staticmethod
    def _haversine_m(lat1, lng1, lat2, lng2):
        r = 6371000
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = math.radians(lat2 - lat1)
        dl = math.radians(lng2 - lng1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return 2 * r * math.asin(math.sqrt(a))

    @staticmethod
    def _get_next_delivery_stop(route_id):
        """Next pending stop in optimized delivery order — only one at a time."""
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, lat, lng, geometry_index
                FROM stops
                WHERE route_id = %s
                  AND status = 'pending'
                  AND record_status = 'A'
                ORDER BY COALESCE(optimization_order, 999999), priority
                LIMIT 1
                """,
                [route_id],
            )
            row = cursor.fetchone()

        if not row:
            return None

        return {
            "id": row[0],
            "lat": float(row[1]),
            "lng": float(row[2]),
            "geometry_index": row[3],
        }

    @staticmethod
    def _get_pending_stop_count(route_id):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT get_pending_stop_count_function(%s)",
                [route_id],
            )
            return cursor.fetchone()[0]

    @staticmethod
    def _closest_geometry_index(geometry, lat, lng):
        closest_idx = 0
        min_dist = float("inf")
        for idx, pt in enumerate(geometry):
            dist = abs(pt[1] - lat) + abs(pt[0] - lng)
            if dist < min_dist:
                min_dist = dist
                closest_idx = idx
        return closest_idx

    @staticmethod
    def _get_driver_id(route_id):
        with connection.cursor() as cursor:
            cursor.execute("SELECT driver_id FROM routes WHERE id = %s", [route_id])
            row = cursor.fetchone()
        return row[0] if row else None

    @staticmethod
    def check_immediate_stop_arrival(route_id):
        """If driver is already at the next stop when route starts, pause immediately."""
        driver_id = DriverSimulationService._get_driver_id(route_id)
        if not driver_id:
            return None

        driver_loc = UserService1.get_driver_location_service(driver_id)
        if not driver_loc or driver_loc.get("lat") is None:
            return None

        simulation = DriverSimulationService.get_simulation_service(route_id)
        if not simulation:
            return None

        lat = float(driver_loc["lat"])
        lng = float(driver_loc["lng"])
        current_index = simulation["current_index"]

        reached = DriverSimulationService._find_reached_stop(
            route_id, lat, lng, current_index
        )
        if reached:
            return DriverSimulationService._pause_at_stop(route_id, reached, driver_id)
        return None

    @staticmethod
    def can_confirm_delivery(route_id, stop_id):
        """Validate (and self-heal) delivery confirmation for the active stop."""
        simulation = DriverSimulationService.get_simulation_service(route_id)
        if not simulation:
            return False

        stop_id = int(stop_id)
        next_stop = DriverSimulationService._get_next_delivery_stop(route_id)
        if not next_stop or int(next_stop["id"]) != stop_id:
            return False

        active_id = simulation.get("active_stop_id")
        if active_id is not None and int(active_id) == stop_id:
            if simulation["is_paused"]:
                return True
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE driver_simulations
                    SET is_paused = TRUE, active_stop_id = %s
                    WHERE route_id = %s
                    """,
                    [stop_id, route_id],
                )
            return True

        driver_id = DriverSimulationService._get_driver_id(route_id)
        driver_loc = UserService1.get_driver_location_service(driver_id) if driver_id else None
        if not driver_loc or driver_loc.get("lat") is None:
            return False

        dist_m = DriverSimulationService._haversine_m(
            float(driver_loc["lat"]),
            float(driver_loc["lng"]),
            next_stop["lat"],
            next_stop["lng"],
        )
        if dist_m > STOP_REACH_RADIUS_M:
            return False

        DriverSimulationService._pause_at_stop(route_id, next_stop, driver_id)
        return True

    @staticmethod
    def _find_reached_stop(route_id, lat, lng, current_index):
        """Only the next stop in delivery order can be reached."""
        stop = DriverSimulationService._get_next_delivery_stop(route_id)
        if not stop:
            return None

        dist_m = DriverSimulationService._haversine_m(
            lat, lng, stop["lat"], stop["lng"]
        )
        geom_idx = stop["geometry_index"]

        if dist_m <= STOP_REACH_RADIUS_M:
            return stop

        if geom_idx is not None and current_index == geom_idx:
            return stop

        if geom_idx is not None and current_index > geom_idx and dist_m <= STOP_REACH_RADIUS_M * 2:
            return stop

        return None

    @staticmethod
    def _pause_at_stop(route_id, stop, driver_id):
        UserService1.update_driver_location_service(
            driver_id, stop["lat"], stop["lng"]
        )

        geom_idx = stop["geometry_index"]
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE driver_simulations
                SET is_paused = TRUE,
                    current_index = COALESCE(%s, current_index),
                    active_stop_id = %s
                WHERE route_id = %s
                """,
                [geom_idx, stop["id"], route_id],
            )

        return {
            "reached_stop": True,
            "stop_id": stop["id"],
        }

    @staticmethod
    def move_driver(route_id: int):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT driver_id, status FROM routes WHERE id = %s",
                [route_id],
            )
            row = cursor.fetchone()

        if not row:
            return False

        driver_id = row[0]
        route_status = row[1]

        if route_status in ("completed", "cancelled"):
            return {"completed": True, "message": f"Route is {route_status}"}

        if DriverSimulationService._get_pending_stop_count(route_id) == 0:
            from routes.services.route_service import RouteService
            RouteService.update_route_status_service(route_id, "completed")
            return {"completed": True, "message": "Route completed"}

        geometry = DriverSimulationService.get_route_geometry(route_id)
        if not geometry:
            return {"message": "Route geometry not found. Start the route again."}

        simulation = DriverSimulationService.get_simulation_service(route_id)
        if not simulation:
            return {"message": "Simulation not initialized. Start the route first."}

        current_index = simulation["current_index"]

        if simulation["is_paused"]:
            active_stop_id = simulation.get("active_stop_id")
            if not active_stop_id:
                next_stop = DriverSimulationService._get_next_delivery_stop(route_id)
                active_stop_id = next_stop["id"] if next_stop else None

            return {
                "paused": True,
                "reached_stop": True,
                "stop_id": active_stop_id,
            }

        if current_index >= len(geometry):
            next_stop = DriverSimulationService._get_next_delivery_stop(route_id)
            if next_stop:
                return DriverSimulationService._pause_at_stop(
                    route_id, next_stop, driver_id
                )
            from routes.services.route_service import RouteService
            RouteService.update_route_status_service(route_id, "completed")
            return {"completed": True, "message": "Route completed"}

        point = geometry[current_index]
        lng, lat = point[0], point[1]

        driver_loc = UserService1.get_driver_location_service(driver_id)
        reached = None
        if driver_loc and driver_loc.get("lat") is not None:
            reached = DriverSimulationService._find_reached_stop(
                route_id,
                float(driver_loc["lat"]),
                float(driver_loc["lng"]),
                current_index,
            )
        if not reached:
            reached = DriverSimulationService._find_reached_stop(
                route_id, lat, lng, current_index
            )

        if reached:
            return DriverSimulationService._pause_at_stop(route_id, reached, driver_id)

        UserService1.update_driver_location_service(driver_id, lat, lng)
        DriverSimulationService.update_simulation_service(route_id)
        return {"moved": True, "current_index": current_index + 1, "lat": lat, "lng": lng}

    @staticmethod
    def sync_after_geometry_rebuild(route_id):
        """Re-align simulation index after route geometry changes (e.g. new stop added)."""
        simulation = DriverSimulationService.get_simulation_service(route_id)
        geometry = DriverSimulationService.get_route_geometry(route_id)
        if not simulation or not geometry:
            return

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT driver_id FROM routes WHERE id = %s",
                [route_id],
            )
            driver_id = cursor.fetchone()[0]

        driver_loc = UserService1.get_driver_location_service(driver_id)
        if not driver_loc or driver_loc.get("lat") is None:
            return

        lat = float(driver_loc["lat"])
        lng = float(driver_loc["lng"])
        closest_idx = DriverSimulationService._closest_geometry_index(geometry, lat, lng)

        with connection.cursor() as cursor:
            if simulation["is_paused"] and simulation.get("active_stop_id"):
                cursor.execute(
                    """
                    SELECT id , geometry_index
                    FROM stops
                    WHERE route_id = %s AND record_status = 'A' AND status = 'pending'
                    ORDER BY COALESCE(optimization_order , 999999)
                    LIMIT 1
                    """,
                    [route_id],
                )

                next_stop = cursor.fetchone()

                if next_stop:
                    active_stop_id = next_stop[0]
                    geom_idx = next_stop[1]
                else:
                    active_stop_id = None
                    geom_idx = closest_idx

                
                cursor.execute(
                    """
                    UPDATE driver_simulations
                    SET current_index = COALESCE(%s, %s),
                        active_stop_id = %s
                    WHERE route_id = %s
                    """,
                    [geom_idx, closest_idx, active_stop_id , route_id],
                )
            else:
                cursor.execute(
                    """
                    UPDATE driver_simulations
                    SET current_index = %s, active_stop_id = NULL
                    WHERE route_id = %s
                    """,
                    [closest_idx, route_id],
                )

    @staticmethod
    def create_simulation_service(route_id):
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT create_driver_simulation_function(%s)",
                    [route_id],
                )

            geometry = DriverSimulationService.get_route_geometry(route_id)
            if not geometry:
                return True

            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT driver_id FROM routes WHERE id = %s",
                    [route_id],
                )
                driver_id = cursor.fetchone()[0]

            driver_loc = UserService1.get_driver_location_service(driver_id)
            if not driver_loc or driver_loc.get("lat") is None or driver_loc.get("lng") is None:
                return True

            lat = float(driver_loc["lat"])
            lng = float(driver_loc["lng"])
            closest_idx = DriverSimulationService._closest_geometry_index(geometry, lat, lng)

            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE driver_simulations
                    SET current_index = %s, active_stop_id = NULL, is_paused = FALSE
                    WHERE route_id = %s
                    """,
                    [closest_idx, route_id],
                )

            UserService1.update_driver_location_service(driver_id, lat, lng)
            return True

    @staticmethod
    def get_simulation_service(route_id):
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT current_index, is_paused, active_stop_id
                FROM driver_simulations
                WHERE route_id = %s
                """,
                [route_id],
            )
            row = cursor.fetchone()

        if not row:
            return None
        return {
            "current_index": row[0],
            "is_paused": row[1],
            "active_stop_id": row[2],
        }

    @staticmethod
    def update_simulation_service(route_id):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT update_driver_simulation_function(%s)",
                [route_id],
            )
        return True

    @staticmethod
    def get_route_geometry(route_id):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM get_route_geometry_function(%s)",
                [route_id],
            )
            row = cursor.fetchone()

        if not row:
            return None

        geometry = row[0]
        if isinstance(geometry, str):
            geometry = json.loads(geometry)

        return geometry

    @staticmethod
    def pause_simulation_service(route_id):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT pause_driver_simulation_function(%s)",
                [route_id],
            )
        return True

    @staticmethod
    def resume_simulation_service(route_id):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT resume_driver_simulation_function(%s)",
                [route_id],
            )
        return True

    @staticmethod
    def is_stop_active(route_id, stop_id):
        simulation = DriverSimulationService.get_simulation_service(route_id)
        if not simulation or not simulation["is_paused"]:
            return False

        active_id = simulation.get("active_stop_id")
        if active_id is None:
            return False

        return int(active_id) == int(stop_id)
