from django.urls import path
from routes.views.route_views import *
from routes.views.stop_views import *
from routes.views.route_status_view import *
from routes.views.driver_location_views import *
from routes.views.route_optimization_view import RouteOptimizationView
from routes.views.driver_simulation_views import SimulateDriverMovementView
from routes.views.dashboard_view import DashboardStatsView
from routes.views.failed_delivery_views import FailedDeliveriesListView, CreateRetryRouteView, MarkPermanentlyFailedView
from routes.views.auto_routing_views import AutoRoutingView
from routes.views.warehouse_views import WarehouseListView, WarehouseDetailView
from routes.views.live_status_view import LiveStatusView

urlpatterns = [
    path("create/", CreateRouteView.as_view()),
    path("", RoutesListView.as_view()),
    path("<int:route_id>/", RouteDetailView.as_view()),
    path("delete/<int:route_id>/", DeleteRouteView.as_view()),
    path("stops/create/", CreateStopView.as_view()),
    path("stops/<int:route_id>/", RouteStopsView.as_view()),
    path("stop/<int:stop_id>/", StopDetailView.as_view()),
    path("stop/delete/<int:stop_id>/", DeleteStopView.as_view()),
    path("update/<int:route_id>/",UpdateRouteView.as_view()),
    path("stop/update/<int:stop_id>/",UpdateStopView.as_view()),
    path("status/<int:route_id>/",UpdateRouteStatusView.as_view()),
    path("my-routes/",GetDriverRoutesView.as_view()),
    path("stops/<int:stop_id>/status/",UpdateStopStatusView.as_view()),
    path("update-location/",UpdateDriverLocationView.as_view()),
    path("driver-location/<int:driver_id>/",DriverLocationView.as_view()),
    path("<int:route_id>/optimization/",RouteOptimizationView.as_view()),
    path("<int:route_id>/simulate/",SimulateDriverMovementView.as_view()),
    path("<int:route_id>/assign-driver/", AssignDriverView.as_view()),
    path("<int:route_id>/smart-drivers/", SmartDriverAssignmentView.as_view()),
    path("dashboard-stats/", DashboardStatsView.as_view()),
    path("failed-deliveries/", FailedDeliveriesListView.as_view()),
    path("retry-route/", CreateRetryRouteView.as_view()),
    path("stop/permanently-fail/<int:stop_id>/", MarkPermanentlyFailedView.as_view()),
    path("auto-routing/", AutoRoutingView.as_view()),
    path("warehouses/", WarehouseListView.as_view()),
    path("warehouses/<int:warehouse_id>/", WarehouseDetailView.as_view()),
    path("<int:route_id>/live-status/",LiveStatusView.as_view()),
    path("route-filter-drivers/",RouteFilterDriversView.as_view(),name="route-filter-drivers",),
]