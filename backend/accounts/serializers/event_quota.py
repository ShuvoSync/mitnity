from rest_framework import serializers
from accounts.models import EventQuota


class EventQuotaSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventQuota
        fields = "__all__"
        read_only_fields = ["id", "user", "created_at", "updated_at"]

    def validate(self, attrs):
        if attrs.get("quota") < 0:
            raise serializers.ValidationError("Quota cannot be negative.")
        return attrs
