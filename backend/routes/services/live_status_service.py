from accounts.service.user_service import UserService1
from routes.services.driver_simulation_service import DriverSimulationService
from routes.services.osrm_service import OSRMService
from routes.services.route_service import RouteService
from routes.services.stop_service import StopService


class LiveStatusService:

    @staticmethod
    def get_live_status(route_id):
        route = RouteService.get_route_by_id_service(route_id)
        if not route:
            return None

        stops = StopService.get_route_stops_service(route_id)
        active_stop = None
        for stop in stops:
            if stop["is_active"]:
                active_stop = stop
                break

        simulation = DriverSimulationService.get_simulation_service(route_id)
        if not simulation:
            simulation = {
                "current_index": 0,
                "is_paused": False,
                "active_stop_id": None,
            }

        geometry = DriverSimulationService.get_route_geometry(route_id) or []
        current_index = min(
            simulation.get("current_index", 0), 
            len(geometry)
        )
        remaining_geometry = geometry[current_index:]

        driver = None
        if route["driver_id"]:
            driver = UserService1.get_driver_location_service(route["driver_id"])

        distance_km = 0
        duration_min = 0

        if driver:
            pending_stops = [
                stop for stop in stops 
                if stop["status"] == "pending"
            ]

            if pending_stops:
                route_points = [
                    {
                        "lat": float(driver["lat"]),
                        "lng": float(driver["lng"]),
                        "priority": 0,
                    }
                ]

                for stop in pending_stops:
                    route_points.append({
                        "lat": float(stop["lat"]),
                        "lng": float(stop["lng"]),
                        "priority": stop["priority"],
                    })

                result = OSRMService.get_route(route_points)
                if result:
                    distance_km = result["distance_km"]
                    duration_min = result["duration_min"]

        return {
            "route": route,
            "driver": driver,
            "stops": stops,
            "simulation": simulation,
            "remaining_geometry": remaining_geometry,
            "current_index": current_index,
            "active_stop": active_stop,
            "distance_km": distance_km,
            "duration_min": duration_min,
        }