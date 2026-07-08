from rest_framework import serializers

class RouteStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["planned","in_progress","completed","cancelled"])