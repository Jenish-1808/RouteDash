from django.db import connection

class WarehouseService:

    @staticmethod
    def create_warehouse_service(name, address, lat, lng):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT create_warehouse_function(%s, %s, %s, %s)",
                [name, address, lat, lng]
            )
            warehouse_id = cursor.fetchone()[0]
        return warehouse_id

    @staticmethod
    def get_all_warehouses_service():
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM get_all_warehouses_function()")
            rows = cursor.fetchall()

        warehouses = []
        for row in rows:
            warehouses.append({
                "id": row[0],
                "name": row[1],
                "address": row[2],
                "lat": float(row[3]),
                "lng": float(row[4])
            })
        return warehouses

    @staticmethod
    def get_warehouse_by_id_service(warehouse_id):
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM get_warehouse_by_id_function(%s)", [warehouse_id])
            row = cursor.fetchone()

        if not row:
            return None

        return {
            "id": row[0],
            "name": row[1],
            "address": row[2],
            "lat": float(row[3]),
            "lng": float(row[4])
        }

    @staticmethod
    def delete_warehouse_service(warehouse_id):
        with connection.cursor() as cursor:
            cursor.execute("SELECT delete_warehouse_function(%s)", [warehouse_id])
        return True

    @staticmethod
    def update_route_warehouse_service(route_id, warehouse_id):
        with connection.cursor() as cursor:
            cursor.execute("SELECT update_route_warehouse_function(%s, %s)", [route_id, warehouse_id])
        return True

    @staticmethod
    def update_warehouse_service(warehouse_id, name, address, lat, lng):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT update_warehouse_function(%s, %s, %s, %s, %s)",
                [warehouse_id, name, address, lat, lng]
            )
        return True

    @staticmethod
    def find_nearest_warehouse_service(lat, lng):
        with connection.cursor() as cursor:
            cursor.execute("SELECT find_nearest_warehouse_function(%s, %s)", [lat, lng])
            res = cursor.fetchone()
            return res[0] if res else None
