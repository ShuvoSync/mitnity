from rest_framework import serializers

from accounts.models import EventQuota


class EventQuotaSerializer(serializers.ModelSerializer):
    """Read-only: users must not be able to raise their own limits."""

    class Meta:
        model = EventQuota
        exclude = ["user"]
        read_only_fields = [
            f.name for f in EventQuota._meta.fields if f.name != "user"
        ]
