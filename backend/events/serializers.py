from django.utils import timezone
from rest_framework import serializers

from accounts.serializers.fields import NormalizedEmailField
from core.uploads import SafeImageField
from events.models import Event, Registration


class SingleLineField(serializers.CharField):
    """Removes line breaks, which are not allowed in email subjects."""

    def to_internal_value(self, data):
        return " ".join(super().to_internal_value(data).split())


class EventSerializer(serializers.ModelSerializer):
    """What the organizer sees and edits."""

    title = SingleLineField(max_length=120)
    cover_image = SafeImageField(required=False, allow_null=True)
    capacity = serializers.IntegerField(
        min_value=1, max_value=100000, required=False, allow_null=True
    )

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "slug",
            "description",
            "venue",
            "cover_image",
            "timezone",
            "starts_at",
            "ends_at",
            "capacity",
            "status",
            "created_at",
        ]
        read_only_fields = ["slug", "status", "created_at"]

    def validate(self, attrs):
        starts_at = attrs.get("starts_at") or self.instance.starts_at
        ends_at = attrs.get("ends_at") or self.instance.ends_at
        if ends_at <= starts_at:
            raise serializers.ValidationError("The event must end after it starts.")
        if self.instance is None and starts_at <= timezone.now():
            raise serializers.ValidationError("The event must start in the future.")
        return attrs


class PublicEventSerializer(serializers.ModelSerializer):
    """What anyone with the link sees. No owner details or guest numbers."""

    class Meta:
        model = Event
        fields = [
            "title",
            "slug",
            "description",
            "venue",
            "cover_image",
            "timezone",
            "starts_at",
            "ends_at",
            "status",
        ]
        read_only_fields = fields


class JoinSerializer(serializers.Serializer):
    name = SingleLineField(max_length=100)
    email = NormalizedEmailField()


class MessageSerializer(serializers.Serializer):
    message = serializers.CharField(read_only=True)


class GuestSerializer(serializers.ModelSerializer):
    """For the organizer. Never includes the ticket code."""

    class Meta:
        model = Registration
        fields = ["id", "name", "email", "status", "checked_in_at", "created_at"]
        read_only_fields = fields


class CheckInSerializer(serializers.Serializer):
    ticket_code = serializers.CharField(max_length=64)


class TicketSerializer(serializers.ModelSerializer):
    """For the guest who holds the ticket code."""

    event = PublicEventSerializer(read_only=True)

    class Meta:
        model = Registration
        fields = ["name", "status", "checked_in_at", "event"]
        read_only_fields = fields
