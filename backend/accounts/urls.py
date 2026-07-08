from django.urls import path
from .views import (
    RegisterView, LoginView, ProfileView, DriversListView,
    UpdateLocationView, CustomTokenRefreshView,
)
from .view.availability_views import UpdateAvailabilityView

urlpatterns = [
    path('register/', RegisterView.as_view()),
    path('login/', LoginView.as_view()),
    path('profile/', ProfileView.as_view()),
    path('drivers/', DriversListView.as_view()),
    path('update-location/', UpdateLocationView.as_view()),
    path('token/refresh/', CustomTokenRefreshView.as_view(), name='token_refresh'),
    path("availability/",UpdateAvailabilityView.as_view()),
      
]