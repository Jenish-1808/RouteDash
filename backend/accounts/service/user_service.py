from django.db import connection


class UserService1:

    @staticmethod
    def update_driver_location_service(user_id: int, lat: float, lng: float) -> bool:
        """Updates the driver's location by calling a database function."""
        query = """
            SELECT update_user_location(%s, %s, %s)
        """
        
        with connection.cursor() as cursor:
            cursor.execute(query, [user_id, lat, lng])

        return True
    
    @staticmethod
    def get_driver_location_service(driver_id: int) -> dict | None:
        """Fetches the latest coordinates and update timestamp for a given driver."""
        query = """
            SELECT current_lat, current_lng, last_location_update
            FROM users
            WHERE id = %s
        """

        with connection.cursor() as cursor:
            cursor.execute(query, [driver_id])
            row = cursor.fetchone()

        if not row:
            return None

        return {
            
        "lat": float(row[0]) if row[0] else None,
        "lng": float(row[1]) if row[1] else None,
        "last_location_update": row[2]
        }
    
    @staticmethod
    def update_driver_availability_service(driver_id: int, status: str) -> bool:
        """Updates the driver's availability status in the database."""
        query = """
            SELECT update_driver_availability_status(%s, %s)
        """

        with connection.cursor() as cursor:
            cursor.execute(query, [driver_id, status])

        return True