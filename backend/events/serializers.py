from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers
from accounts.serializers.fields import NormalizedEmailField
from core.uploads import SafeImageField
from events import orders
from events.models import (
    Event,
    EventHelper,
    Order,
    OrderItem,
    Registration,
    TicketType,
)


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
    city = SingleLineField(max_length=100, required=False, allow_blank=True)

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "slug",
            "description",
            "category",
            "format",
            "venue",
            "city",
            "online_url",
            "visibility",
            "cover_image",
            "timezone",
            "starts_at",
            "ends_at",
            "capacity",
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
        return attrs


class TicketTypeSerializer(serializers.ModelSerializer):
    """What the organizer sees and edits."""

    name = SingleLineField(max_length=60)
    price = serializers.DecimalField(
        max_digits=8, decimal_places=2, min_value=0, required=False
    )
    places = serializers.IntegerField(
        min_value=0, max_value=100000, required=False, allow_null=True
    )

    class Meta:
        model = TicketType
        fields = [
            "id",
            "name",
            "description",
            "price",
            "places",
            "sales_start",
            "sales_end",
            "on_sale",
        ]

    def validate(self, attrs):
        start = attrs.get("sales_start", getattr(self.instance, "sales_start", None))
        end = attrs.get("sales_end", getattr(self.instance, "sales_end", None))
        if start and end and end <= start:
            raise serializers.ValidationError("The sale must end after it starts.")
        return attrs


class PublicEventSerializer(serializers.ModelSerializer):
    """What anyone with the link sees. No owner details or guest numbers."""
    class Meta:
        model = Event
        fields = [
            "title",
            "slug",
            "description",
            "category",
            "format",
            "venue",
            "city",
            "cover_image",
            "timezone",
            "starts_at",
            "ends_at",
            "currency",
            "status",
        ]
        read_only_fields = fields


class PublicTicketTypeSerializer(serializers.ModelSerializer):
    sold_out = serializers.SerializerMethodField()

    class Meta:
        model = TicketType
        fields = [
            "id",
            "name",
            "description",
            "price",
            "sales_start",
            "sales_end",
            "on_sale",
            "sold_out",
        ]
        read_only_fields = fields

    def get_sold_out(self, kind) -> bool:
        taken = self.context["taken"]
        return not orders.fits(kind.event, {kind: 1}, taken)


class PublicEventDetailSerializer(PublicEventSerializer):
    """The event page: also the ticket types."""

    ticket_types = serializers.SerializerMethodField()

    class Meta(PublicEventSerializer.Meta):
        fields = [*PublicEventSerializer.Meta.fields, "visibility", "ticket_types"]
        read_only_fields = fields

    @extend_schema_field(PublicTicketTypeSerializer(many=True))
    def get_ticket_types(self, event):
        context = {"taken": orders.places_taken(event)}
        return PublicTicketTypeSerializer(
            event.ticket_types.all(), many=True, context=context
        ).data


class FoundEventSerializer(PublicEventSerializer):
    """A search result."""

    from_price = serializers.DecimalField(
        max_digits=8, decimal_places=2, read_only=True, allow_null=True
    )

    class Meta(PublicEventSerializer.Meta):
        fields = [*PublicEventSerializer.Meta.fields, "from_price"]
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


class ChosenTicketSerializer(serializers.Serializer):
    ticket_type = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1, max_value=orders.MAX_TICKETS)


class JoinSerializer(serializers.Serializer):
    """`items` may be left out if the event has only one ticket type."""

    name = SingleLineField(max_length=100)
    email = NormalizedEmailField()
    items = ChosenTicketSerializer(many=True, required=False, max_length=20)


class MessageSerializer(serializers.Serializer):
    message = serializers.CharField(read_only=True)


class GuestSerializer(serializers.ModelSerializer):
    """One ticket, for the organizer. Never includes the ticket code."""

    ticket_type = serializers.CharField(source="ticket_type.name", read_only=True)

    class Meta:
        model = Registration
        fields = [
            "id",
            "name",
            "email",
            "ticket_type",
            "status",
            "checked_in_at",
            "created_at",
        ]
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
    ticket_type = serializers.CharField(source="ticket_type.name", read_only=True)
    online_url = serializers.SerializerMethodField()

    class Meta:
        model = Registration
        fields = ["name", "ticket_type", "status", "checked_in_at", "online_url", "event"]
        read_only_fields = fields

    def get_online_url(self, ticket) -> str:
        valid = ticket.status == Registration.Status.JOINED
        return ticket.event.online_url if valid else ""


class OrderItemSerializer(serializers.ModelSerializer):
    ticket_type = serializers.CharField(source="ticket_type.name", read_only=True)

    class Meta:
        model = OrderItem
        fields = ["ticket_type", "quantity", "unit_price"]
        read_only_fields = fields


class OrganizerOrderSerializer(serializers.ModelSerializer):
    """For the organizer. Never includes the secret code."""

    items = OrderItemSerializer(many=True, read_only=True)
    total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "name",
            "email",
            "status",
            "items",
            "total",
            "reserved_until",
            "created_at",
        ]
        read_only_fields = fields


class OrderTicketSerializer(serializers.ModelSerializer):
    ticket_type = serializers.CharField(source="ticket_type.name", read_only=True)

    class Meta:
        model = Registration
        fields = ["ticket_code", "ticket_type", "status", "checked_in_at"]
        read_only_fields = fields


class OrderSerializer(serializers.ModelSerializer):
    """For the guest who holds the order code."""

    items = OrderItemSerializer(many=True, read_only=True)
    tickets = OrderTicketSerializer(many=True, read_only=True)
    total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    event = PublicEventSerializer(read_only=True)
    checkout_url = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "name",
            "status",
            "items",
            "total",
            "tickets",
            "reserved_until",
            "checkout_url",
            "event",
        ]
        read_only_fields = fields

    def get_checkout_url(self, order) -> str | None:
        """Only after confirming an order that costs money."""
        return self.context.get("checkout_url")


class MyOrderSerializer(serializers.ModelSerializer):
    """For the account that owns the email of the order, so it may hold the code."""

    event = PublicEventSerializer(read_only=True)
    ticket_count = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ["code", "status", "ticket_count", "event"]
        read_only_fields = fields

    def get_ticket_count(self, order) -> int:
        """Valid tickets, or the number that was asked for if there are none yet."""
        if order.status == Order.Status.CONFIRMED:
            valid = Registration.Status.JOINED
            return sum(ticket.status == valid for ticket in order.tickets.all())
        return sum(item.quantity for item in order.items.all())


class ConfirmOrderSerializer(serializers.Serializer):
    waitlist = serializers.BooleanField(default=False)
