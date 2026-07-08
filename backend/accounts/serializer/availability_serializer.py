from rest_framework import serializers

class DriverAvailabilitySerializer(serializers.Serializer):
    availability_status = serializers.ChoiceField(
        choices=["available", "unavailable", "on_route"]
    )