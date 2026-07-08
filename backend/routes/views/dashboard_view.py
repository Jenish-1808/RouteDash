from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from accounts.authentication import CustomJWTAuthentication
from accounts.permission import IsAdminRole
from django.db import connection

class DashboardStatsView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        with connection.cursor() as cursor:
            # 1. Route KPIs (Planned, In Progress, Completed Today)
            cursor.execute("""
                SELECT
                    COUNT(*) FILTER (WHERE status = 'planned')      AS planned_routes,
                    COUNT(*) FILTER (WHERE status = 'in_progress')  AS active_routes,
                    COUNT(*) FILTER (WHERE status = 'completed')    AS completed_routes
                FROM routes
                WHERE record_status = 'A'
            """)
            r = cursor.fetchone()
            planned_routes   = r[0] or 0
            active_routes    = r[1] or 0
            completed_routes = r[2] or 0

            # 2. Stop KPIs (Failed Deliveries, Pending Stops, Delivered Stops)
            cursor.execute("""
                SELECT
                    COUNT(s.id) FILTER (WHERE s.status = 'failed')        AS failed_stops,
                    COUNT(s.id) FILTER (WHERE s.status = 'pending')       AS pending_stops,
                    COUNT(s.id) FILTER (WHERE s.status = 'delivered')     AS delivered_stops
                FROM stops s
                JOIN routes r ON s.route_id = r.id
                WHERE s.record_status = 'A' AND r.record_status = 'A'
            """)
            s = cursor.fetchone()
            failed_stops    = s[0] or 0
            pending_stops   = s[1] or 0
            delivered_stops = s[2] or 0

            # 3. Driver KPIs (Available, On Route)
            cursor.execute("""
                SELECT 
                    COUNT(*) FILTER (WHERE availability_status = 'available') AS available,
                    COUNT(*) FILTER (WHERE availability_status = 'on_route') AS on_route
                FROM users
                WHERE role = 'driver' AND is_active = TRUE
            """)
            d = cursor.fetchone()
            available_drivers = d[0] or 0
            on_route_drivers = d[1] or 0

            # 4. Operational Panels Data
            # 4a. Active Routes (top 5)
            cursor.execute("""
                SELECT r.id, COALESCE(u.full_name, 'Unassigned') as driver_name, r.date
                FROM routes r
                LEFT JOIN users u ON r.driver_id = u.id
                WHERE r.status = 'in_progress' AND r.record_status = 'A'
                ORDER BY r.date DESC LIMIT 5
            """)
            active_routes_list = [{"id": row[0], "driver": row[1], "date": row[2]} for row in cursor.fetchall()]

            # 4b. Failed Delivery Queue (top 5)
            cursor.execute("""
                SELECT s.id, s.address, s.package_description, s.failed_at
                FROM stops s
                JOIN routes r ON s.route_id = r.id
                WHERE s.status = 'failed' AND s.record_status = 'A'
                ORDER BY s.failed_at DESC NULLS LAST LIMIT 5
            """)
            failed_queue = [{"id": row[0], "address": row[1], "package": row[2], "failed_at": row[3]} for row in cursor.fetchall()]

            # 4c. Driver Status (top 5 available/on_route)
            cursor.execute("""
                SELECT id, full_name, availability_status
                FROM users
                WHERE role = 'driver' AND is_active = TRUE
                ORDER BY CASE WHEN availability_status = 'on_route' THEN 1 WHEN availability_status = 'available' THEN 2 ELSE 3 END
                LIMIT 5
            """)
            driver_status_list = [{"id": row[0], "name": row[1], "status": row[2]} for row in cursor.fetchall()]

            # 4d. Recent Deliveries (top 5 delivered stops today)
            cursor.execute("""
                SELECT s.id, s.address, COALESCE(u.full_name, 'Unknown') as driver_name
                FROM stops s
                JOIN routes r ON s.route_id = r.id
                LEFT JOIN users u ON r.driver_id = u.id
                WHERE s.status = 'delivered' AND s.record_status = 'A' AND r.date = CURRENT_DATE
                ORDER BY s.id DESC LIMIT 5
            """)
            recent_deliveries = [{"id": row[0], "address": row[1], "driver": row[2]} for row in cursor.fetchall()]


        attempted = delivered_stops + failed_stops
        success_rate = round((delivered_stops / attempted * 100), 1) if attempted > 0 else 0.0

        return Response({
            "kpis": {
                "planned_routes": planned_routes,
                "active_routes": active_routes,
                "completed_routes": completed_routes,
                "failed_deliveries": failed_stops,
                "available_drivers": available_drivers,
                "on_route_drivers": on_route_drivers,
                "pending_stops": pending_stops,
                "success_rate": success_rate,
            },
            "panels": {
                "active_routes": active_routes_list,
                "failed_queue": failed_queue,
                "driver_status": driver_status_list,
                "recent_deliveries": recent_deliveries,
            }
        })
