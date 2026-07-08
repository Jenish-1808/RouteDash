from rest_framework import serializers

class CreateRouteSerializer(serializers.Serializer):
    driver_id = serializers.IntegerField(required=False, allow_null=True)
    date = serializers.DateField()

class RouteIdSerializer(serializers.Serializer):
    route_id = serializers.IntegerField()

class UpdateRouteSerializer(serializers.Serializer):
    driver_id = serializers.IntegerField(required=False, allow_null=True)
    date = serializers.DateField()

class AssignDriverSerializer(serializers.Serializer):
    driver_id = serializers.IntegerField()