from math import asin, cos, radians, sin, sqrt
from django.db import connection
from accounts.service.user_service import UserService1
from routes.services.osrm_service import OSRMService

PRIORITY_WEIGHT = 10  # minutes of travel time per priority level


class RouteOptimizationService:

    @staticmethod
    def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        r = 6371
        dlat = radians(lat2 - lat1)
        dlng = radians(lng2 - lng1)
        a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2) ** 2
        return 2 * r * asin(sqrt(a))

    @staticmethod
    def get_driver_start_position(route_id: int):
        with connection.cursor() as cursor:
            cursor.execute("SELECT driver_id, status FROM routes WHERE id = %s", [route_id])
            row = cursor.fetchone()

        if not row:
            return None

        driver_id, route_status = row[0], row[1]
        location = UserService1.get_driver_location_service(driver_id)

        if not location or location.get("lat") is None or location.get("lng") is None:
            return None

        return {
            "lat": float(location["lat"]),
            "lng": float(location["lng"]),
            "route_status": route_status,
        }

    @staticmethod
    def get_pending_stops(route_id: int) -> list[dict]:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, lat, lng, priority
                FROM stops
                WHERE route_id = %s
                  AND status = 'pending'
                  AND record_status = 'A'
                ORDER BY COALESCE(optimization_order, 999999), priority
                """,
                [route_id],
            )
            rows = cursor.fetchall()

        return [
            {"id": row[0], "lat": float(row[1]), "lng": float(row[2]), "priority": row[3]}
            for row in rows
        ]

    @staticmethod
    def build_optimized_sequence(driver_position: dict, pending_stops: list[dict]) -> list[dict]:
        """
        Priority + OSRM travel-time matrix: greedy sequence using
        score = (priority * WEIGHT) - travel_time_minutes
        """
        if not pending_stops:
            return []

        points = [driver_position] + pending_stops
        matrix = OSRMService.get_duration_matrix(points)

        if not matrix:
            return sorted(
                pending_stops,
                key=lambda s: (
                    -s["priority"],
                    RouteOptimizationService.haversine_km(
                        driver_position["lat"], driver_position["lng"],
                        s["lat"], s["lng"],
                    ),
                ),
            )

        sequence = []
        curr_idx = 0
        remaining_indices = list(range(1, len(points)))

        while remaining_indices:
            best_idx = None
            best_score = -float("inf")
            for idx in remaining_indices:
                duration_sec = matrix[curr_idx][idx]
                if duration_sec is None:
                    duration_sec = 999999.0
                travel_time_min = duration_sec / 60.0
                score = (points[idx]["priority"] * PRIORITY_WEIGHT) - travel_time_min
                if score > best_score:
                    best_score = score
                    best_idx = idx

            sequence.append(points[best_idx])
            remaining_indices.remove(best_idx)
            curr_idx = best_idx

        return sequence

    @staticmethod
    def get_remaining_trip(route_id: int):
        """OSRM route from driver current position through optimized pending stops."""
        driver_position = RouteOptimizationService.get_driver_start_position(route_id)
        pending_stops = RouteOptimizationService.get_pending_stops(route_id)

        if not driver_position or not pending_stops:
            return None

        sequence = RouteOptimizationService.build_optimized_sequence(
            driver_position, pending_stops
        )
        route_points = [driver_position] + sequence
        trip = OSRMService.get_route(route_points)
        if not trip:
            return None

        return {
            "sequence": sequence,
            "geometry": trip["geometry"],
            "distance_km": trip["distance_km"],
            "duration_min": trip["duration_min"],
        }

    @staticmethod
    def save_optimization_order(route_id: int, sequence: list[dict]) -> None:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE stops SET optimization_order = NULL WHERE route_id = %s",
                [route_id],
            )
            for order_no, stop in enumerate(sequence, start=1):
                cursor.execute(
                    "SELECT update_stop_optimization_order_function(%s, %s)",
                    [stop["id"], order_no],
                )

    @staticmethod
    def complete_route_if_no_pending(route_id: int) -> bool:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT get_pending_stop_count_function(%s)",
                [route_id],
            )
            pending_count = cursor.fetchone()[0]

            if pending_count > 0:
                return False

            cursor.execute(
                "SELECT status, driver_id FROM routes WHERE id = %s",
                [route_id],
            )
            row = cursor.fetchone()
            if not row or row[0] in ("completed", "cancelled"):
                return row[0] == "completed" if row else False

            driver_id = row[1]
            if driver_id:
                UserService1.update_driver_availability_service(driver_id, "available")

            cursor.execute(
                "SELECT update_route_status_function(%s, %s)",
                [route_id, "completed"],
            )
            cursor.execute(
                """
                UPDATE driver_simulations
                SET is_paused = FALSE, active_stop_id = NULL
                WHERE route_id = %s
                """,
                [route_id],
            )
        return True

    @staticmethod
    def clear_active_stop_if_deleted(route_id: int, deleted_stop_id: int) -> None:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE driver_simulations
                SET active_stop_id = NULL, is_paused = FALSE
                WHERE route_id = %s AND active_stop_id = %s
                """,
                [route_id, deleted_stop_id],
            )

    @staticmethod
    def rebuild_route(route_id: int) -> dict:
        from routes.services.route_service import RouteService
        from routes.services.driver_simulation_service import DriverSimulationService

        route = RouteService.get_route_by_id_service(route_id)
        pending_stops = RouteOptimizationService.get_pending_stops(route_id)

        if not pending_stops:
            completed = RouteOptimizationService.complete_route_if_no_pending(route_id)
            return {
                "rebuilt": False,
                "completed": completed,
                "message": "Route completed — no pending stops",
            }

        trip_data = RouteOptimizationService.get_remaining_trip(route_id)
        if not trip_data:
            return {
                "rebuilt": False,
                "completed": False,
                "message": "Driver location not available or could not compute route",
            }

        RouteOptimizationService.save_optimization_order(route_id, trip_data["sequence"])
        RouteService.save_route_geometry_service(route_id, trip_data["geometry"])

        if route and route["status"] == "in_progress":
            DriverSimulationService.sync_after_geometry_rebuild(route_id)

        return {
            "rebuilt": True,
            "completed": False,
            "distance_km": trip_data["distance_km"],
            "duration_min": trip_data["duration_min"],
            "stop_count": len(trip_data["sequence"]),
        }
