import datetime
import math
from django.db import connection
from routes.services.geocoding_service import GeocodingService
from routes.services.warehouse_service import WarehouseService
from routes.services.stop_service import StopService
from routes.services.osrm_service import OSRMService

# ── Configurable thresholds ──────────────────────────────────────────
MAX_STOPS_PER_ROUTE = 10
MAX_EXTRA_DISTANCE_KM = 25.0
MAX_EXTRA_DURATION_MIN = 30.0
SAME_WAREHOUSE_BONUS = 15.0
MAX_DRIVER_PROXIMITY_BONUS = 10.0


class RouteMergeService:

    # ── public entry point ───────────────────────────────────────────
    @staticmethod
    def merge_or_create_routes(deliveries, driver_ids, created_by):
        """
        Orchestrator called from AutoRoutingService.
        1) Geocode + attach nearest warehouse
        2) Group by warehouse
        3) For each group: try merge into existing planned route, else create new
        Returns {"message": ..., "routes": [...]}
        """
        valid = RouteMergeService._geocode_deliveries(deliveries)
        if not valid:
            return {"message": "Could not geocode any deliveries", "routes": []}

        groups = RouteMergeService._group_by_warehouse(valid)
        current_date = datetime.date.today()
        result_routes = []

        for warehouse_id, group_dels in groups.items():
            route_id = RouteMergeService._process_warehouse_group(
                warehouse_id, group_dels, driver_ids, current_date, created_by
            )
            if route_id and route_id not in result_routes:
                result_routes.append(route_id)

        return {"message": "Routes created successfully", "routes": result_routes}

    # ── geocode helpers ──────────────────────────────────────────────
    @staticmethod
    def _geocode_deliveries(deliveries):
        valid = []
        for d in deliveries:
            coords = GeocodingService.geocode_address(d["address"])
            if coords:
                d["lat"] = coords["lat"]
                d["lng"] = coords["lng"]
                d["warehouse_id"] = WarehouseService.find_nearest_warehouse_service(
                    coords["lat"], coords["lng"]
                )
                valid.append(d)
        return valid

    @staticmethod
    def _group_by_warehouse(deliveries):
        groups = {}
        for d in deliveries:
            wid = d.get("warehouse_id")
            groups.setdefault(wid, []).append(d)
        return groups

    # ── per-warehouse-group processing ───────────────────────────────
    @staticmethod
    def _process_warehouse_group(warehouse_id, group_dels, driver_ids, route_date, created_by):
        from routes.services.route_optimization_service import RouteOptimizationService

        # 1. Find candidate planned routes from DB
        candidates = RouteMergeService._find_mergeable_routes(warehouse_id, route_date)

        # 2. Score each candidate using OSRM
        best_route_id = None
        best_score = -float("inf")

        new_points = [{"lat": d["lat"], "lng": d["lng"]} for d in group_dels]

        for cand in candidates:
            # Only consider routes whose driver is in our selected list (or unassigned)
            if cand["driver_id"] is not None and cand["driver_id"] not in driver_ids:
                continue

            score = RouteMergeService._calculate_merge_score(cand, new_points)
            if score is not None and score > best_score:
                best_score = score
                best_route_id = cand["route_id"]

        # 3. Merge or create
        if best_route_id is not None:
            route_id = best_route_id
        else:
            route_id = RouteMergeService._create_new_route(
                warehouse_id, group_dels, driver_ids, route_date, created_by
            )

        # 4. Add stops
        for d in group_dels:
            StopService.create_stop_service(
                route_id=route_id,
                address=d["address"],
                contact_name=d.get("contact_name", ""),
                package_id=d.get("package_id"),
                package_description=d.get("package_description", ""),
                priority=d.get("priority", 3),
                skip_rebuild=True,
            )

        # 5. Rebuild once
        RouteOptimizationService.rebuild_route(route_id)
        return route_id

    # ── DB query for merge candidates ────────────────────────────────
    @staticmethod
    def _find_mergeable_routes(warehouse_id, route_date):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM get_merge_candidate_routes(%s, %s, %s)",
                [warehouse_id, route_date, MAX_STOPS_PER_ROUTE],
            )
            rows = cursor.fetchall()

        return [
            {
                "route_id": r[0],
                "driver_id": r[1],
                "driver_name": r[2],
                "warehouse_id": r[3],
                "stop_count": r[4],
                "route_date": r[5],
                "driver_lat": float(r[6]) if r[6] is not None else None,
                "driver_lng": float(r[7]) if r[7] is not None else None,
                "availability": r[8],
            }
            for r in rows
        ]

    # ── OSRM-based merge scoring ─────────────────────────────────────
    @staticmethod
    def _calculate_merge_score(candidate, new_points):
        """
        Score = 100
               - extra_distance_km * 2
               - extra_duration_min * 1.5
               - current_stop_count * 3
               + warehouse_bonus(15)
               + driver_proximity_bonus(0-10)

        Returns None if thresholds exceeded (reject candidate).
        """
        route_id = candidate["route_id"]
        stop_count = candidate["stop_count"]
        remaining_capacity = MAX_STOPS_PER_ROUTE - stop_count

        if remaining_capacity < len(new_points):
            return None

        # Get existing stops for this route
        existing_stops = RouteMergeService._get_route_stop_coords(route_id)

        # Need at least the warehouse/driver as origin; use driver position or first stop
        origin = None
        if candidate["driver_lat"] and candidate["driver_lng"]:
            origin = {"lat": candidate["driver_lat"], "lng": candidate["driver_lng"]}
        elif existing_stops:
            origin = existing_stops[0]

        if not origin:
            # Can't score without an origin — still allow merge with base score
            score = 100.0 - (stop_count * 3.0) + SAME_WAREHOUSE_BONUS
            return score

        # OSRM: current route distance
        current_trip = None
        if existing_stops:
            current_trip = OSRMService.get_route([origin] + existing_stops)

        # OSRM: route with new stops added
        merged_trip = OSRMService.get_route([origin] + existing_stops + new_points)

        if not merged_trip:
            # OSRM failed — fall back to haversine-only scoring
            return RouteMergeService._fallback_score(candidate, new_points)

        current_dist = current_trip["distance_km"] if current_trip else 0.0
        current_dur = current_trip["duration_min"] if current_trip else 0.0

        extra_dist = merged_trip["distance_km"] - current_dist
        extra_dur = merged_trip["duration_min"] - current_dur

        # Threshold check
        if extra_dist > MAX_EXTRA_DISTANCE_KM or extra_dur > MAX_EXTRA_DURATION_MIN:
            return None

        # Compute score
        score = 100.0
        score -= extra_dist * 2.0
        score -= extra_dur * 1.5
        score -= stop_count * 3.0
        score += SAME_WAREHOUSE_BONUS

        # Driver proximity bonus
        if candidate["driver_lat"] and candidate["driver_lng"] and new_points:
            avg_lat = sum(p["lat"] for p in new_points) / len(new_points)
            avg_lng = sum(p["lng"] for p in new_points) / len(new_points)
            dist = RouteMergeService._haversine_km(
                candidate["driver_lat"], candidate["driver_lng"], avg_lat, avg_lng
            )
            # Closer driver gets higher bonus (max 10 at 0km, 0 at >=50km)
            proximity_bonus = max(0.0, MAX_DRIVER_PROXIMITY_BONUS * (1.0 - dist / 50.0))
            score += proximity_bonus

        return score

    @staticmethod
    def _fallback_score(candidate, new_points):
        """Haversine-only score when OSRM is unavailable."""
        stop_count = candidate["stop_count"]
        score = 100.0 - (stop_count * 3.0) + SAME_WAREHOUSE_BONUS

        if candidate["driver_lat"] and candidate["driver_lng"] and new_points:
            avg_lat = sum(p["lat"] for p in new_points) / len(new_points)
            avg_lng = sum(p["lng"] for p in new_points) / len(new_points)
            dist = RouteMergeService._haversine_km(
                candidate["driver_lat"], candidate["driver_lng"], avg_lat, avg_lng
            )
            score -= dist * 2.0
            proximity_bonus = max(0.0, MAX_DRIVER_PROXIMITY_BONUS * (1.0 - dist / 50.0))
            score += proximity_bonus

        return score

    # ── create a brand-new route when no merge candidate qualifies ───
    @staticmethod
    def _create_new_route(warehouse_id, group_dels, driver_ids, route_date, created_by):
        from routes.services.route_service import RouteService

        # Pick best driver: closest available driver to delivery centroid
        avg_lat = sum(d["lat"] for d in group_dels) / len(group_dels)
        avg_lng = sum(d["lng"] for d in group_dels) / len(group_dels)

        best_driver = RouteMergeService._pick_best_driver(driver_ids, avg_lat, avg_lng)

        route_result = RouteService.create_route_service(
            driver_id=best_driver,
            date=route_date.strftime("%Y-%m-%d"),
            created_by=created_by,
            skip_balancing=True,
        )
        route_id = route_result["route_id"]

        if warehouse_id:
            WarehouseService.update_route_warehouse_service(route_id, warehouse_id)

        return route_id

    @staticmethod
    def _pick_best_driver(driver_ids, avg_lat, avg_lng):
        from accounts.services import UserService

        all_drivers = UserService.get_all_drivers()
        best_id = None
        min_dist = float("inf")

        for d in all_drivers:
            if d["id"] not in driver_ids:
                continue
            dlat = d.get("current_lat")
            dlng = d.get("current_lng")
            if dlat is None or dlng is None:
                continue
            dist = RouteMergeService._haversine_km(float(dlat), float(dlng), avg_lat, avg_lng)
            if dist < min_dist:
                min_dist = dist
                best_id = d["id"]

        # Fallback to first selected driver if none have location
        return best_id if best_id else driver_ids[0]

    # ── utility ──────────────────────────────────────────────────────
    @staticmethod
    def _get_route_stop_coords(route_id):
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT lat, lng FROM stops
                WHERE route_id = %s AND status = 'pending' AND record_status = 'A'
                ORDER BY COALESCE(optimization_order, 999999), priority
                """,
                [route_id],
            )
            rows = cursor.fetchall()
        return [{"lat": float(r[0]), "lng": float(r[1])} for r in rows]

    @staticmethod
    def _haversine_km(lat1, lng1, lat2, lng2):
        r = 6371
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = math.radians(lat2 - lat1)
        dl = math.radians(lng2 - lng1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return 2 * r * math.asin(math.sqrt(a))
