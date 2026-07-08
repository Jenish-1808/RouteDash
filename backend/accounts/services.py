from django.db import connection
from django.contrib.auth.hashers import make_password, check_password
from rest_framework_simplejwt.tokens import RefreshToken
from .user_sync import sync_django_user_from_profile

def dictfetchall(cursor):
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]

def dictfetchone(cursor):
    row = cursor.fetchone()
    if row is None:
        return None
    columns = [col[0] for col in cursor.description]
    return dict(zip(columns, row))

class UserService:
    
    @staticmethod
    def register_user(data):
        with connection.cursor() as cursor:
            # Check if user exists
            cursor.execute("SELECT * FROM get_user_by_email(%s)", [data['email']])
            existing = dictfetchone(cursor)
            
            if existing:
                raise ValueError("User already exists")
            
            # Create user
            hashed_password = make_password(data['password'])
            cursor.execute(
                "SELECT * FROM create_user(%s, %s, %s, %s)",
                [data['email'], hashed_password, data['full_name'], data['role']]
            )
            user = dictfetchone(cursor)
            
            return {
                'user': user,
                'message': 'User registered successfully. Please login.'
            }
    
    @staticmethod
    def login_user(email, password):
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM get_user_by_email(%s)", [email])
            user = dictfetchone(cursor)
            
            if not user or not check_password(password, user['password']):
                raise ValueError("Invalid credentials")
            
            django_user = sync_django_user_from_profile(user, password=user["password"])
            django_user.role = user["role"]
            
            refresh = RefreshToken.for_user(django_user)
            
            refresh.payload['user_id'] = user['id']
            refresh.payload['role'] = user['role']
            
            user.pop('password', None)
            
            return {
                'user': user,
                'access': str(refresh.access_token),
                'refresh': str(refresh)
            }
    
    @staticmethod
    def get_profile(user_id):
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, email, full_name, role, is_available, availability_status,
                       current_lat, current_lng, is_active, created_at
                FROM users
                WHERE id = %s
                """,
                [user_id],
            )
            user = dictfetchone(cursor)

            if not user:
                raise ValueError("User not found")
            return user
    
    @staticmethod
    def get_all_drivers():
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT id, full_name, email, is_available, current_lat, current_lng, last_location_update, availability_status, warehouse_id
                FROM users 
                WHERE role = 'driver' AND is_active = TRUE
            """)
            return dictfetchall(cursor)
    
    @staticmethod
    def update_location(user_id, lat, lng):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT update_user_location(%s, %s, %s)",
                [user_id, lat, lng]
            )
        return {"message": "Location updated"}
    
