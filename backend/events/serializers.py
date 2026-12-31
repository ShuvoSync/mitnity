from django.conf import settings
from django.utils import timezone
from rest_framework import serializers
from accounts.serializers.fields import NormalizedEmailField
from core.uploads import SafeImageField
from events.models import Currency, Event, EventHelper, Registration
# Lower prices would be refused by the payment company or eaten by its fee.
MIN_PRICE = {
    Currency.AED: 5,
    Currency.BDT: 100,
    Currency.CAD: 1,
    Currency.EUR: 1,
    Currency.GBP: 1,
    Currency.INR: 100,
    Currency.PKR: 300,
    Currency.USD: 1,
}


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
    price = serializers.DecimalField(
        max_digits=8, decimal_places=2, min_value=0, required=False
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
            "price",
            "currency",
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
        if "price" in attrs or "currency" in attrs:
            self.check_price(attrs)
        return attrs

    def check_price(self, attrs):
        price = attrs.get("price", getattr(self.instance, "price", 0))
        currency = attrs.get("currency", getattr(self.instance, "currency", ""))
        if price == 0:
            return
        if not settings.FEATURES["payments"]:
            raise serializers.ValidationError(
                {"price": "Paid tickets are not available yet."}
            )
        if not currency:
            raise serializers.ValidationError({"currency": "Choose a currency."})
        if price < MIN_PRICE[currency]:
            raise serializers.ValidationError(
                {"price": f"The lowest price is {MIN_PRICE[currency]} {currency}."}
            )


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
            "price",
            "currency",
            "status",
        ]
        read_only_fields = fields


class HelpedEventSerializer(PublicEventSerializer):
    """What a helper sees: the public details and the ID needed to check in."""
    class Meta(PublicEventSerializer.Meta):
        fields = ["id", *PublicEventSerializer.Meta.fields]
        read_only_fields = fields


class HelperSerializer(serializers.ModelSerializer):
    email = NormalizedEmailField()

    class Meta:
        model = EventHelper
        fields = ["id", "email", "created_at"]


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
    """Send ticket_code (from the QR code) or guest_id (from the guest list)."""
    ticket_code = serializers.CharField(max_length=64, required=False)
    guest_id = serializers.UUIDField(required=False)

    def validate(self, attrs):
        if len(attrs) != 1:
            raise serializers.ValidationError("Send either ticket_code or guest_id.")
        return attrs


class TicketSerializer(serializers.ModelSerializer):
    """For the guest who holds the ticket code."""
    event = PublicEventSerializer(read_only=True)

    class Meta:
        model = Registration
        fields = ["name", "status", "reserved_until", "checked_in_at", "event"]
        read_only_fields = fields
