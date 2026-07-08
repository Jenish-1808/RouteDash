from rest_framework import serializers

class CreateStopSerializer(serializers.Serializer):
    route_id = serializers.IntegerField()
    address = serializers.CharField()
    contact_name = serializers.CharField(required=False, allow_blank=True)
    package_id = serializers.CharField(required=False, allow_blank=True)
    package_description = serializers.CharField(required=False, allow_blank=True)
    priority = serializers.IntegerField(default=3)


class UpdateStopSerializer(serializers.Serializer):
    address = serializers.CharField()
    contact_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    package_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    package_description = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    priority = serializers.IntegerField(default=3)

class UpdateStopStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["completed", "failed"])
    failure_reason = serializers.ChoiceField(required = False , choices=[  "Customer Not Available", "Incorrect Address","Customer Refused","Payment Issue","Other"])

    def validate(self, data):
        
        if (data['status'] == "failed" and  not data.get("failure_reason")):
            raise serializers.ValidationError("Failure Reason is Required...")
        
        return data