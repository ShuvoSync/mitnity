import csv

from django.db.models import Min, Q
from django.http import HttpResponse, HttpResponseRedirect
from django.utils.dateparse import parse_datetime
from django.utils.timezone import is_naive, make_aware
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.renderers import TemplateHTMLRenderer
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.permissions import IsVerifiedUser
from events import orders, services
from events.exceptions import EventError, EventFullError
from events.models import Event, EventHelper, Order, Registration, TicketType
from events.serializers import (
    CheckInSerializer,
    ConfirmOrderSerializer,
    EventSerializer,
    FoundEventSerializer,
    GuestSerializer,
    HelpedEventSerializer,
    HelperSerializer,
    JoinSerializer,
    MessageSerializer,
    MyOrderSerializer,
    OrderSerializer,
    OrganizerOrderSerializer,
    PublicEventDetailSerializer,
    TicketSerializer,
    TicketTypeSerializer,
)

CANCELLED = "Cancelled. If you paid, your money will be returned."


class Pagination(PageNumberPagination):
    page_size = 50


# Organizer


class OrganizerMixin:
    """Other people's events give 404, so their existence is not revealed."""

    permission_classes = [IsAuthenticated, IsVerifiedUser]
    serializer_class = EventSerializer
    lookup_url_kwarg = "event_id"

    def get_events(self):
        return services.events_managed_by(self.request.user)

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Event.objects.none()
        return self.get_events()

    def get_event(self):
        return generics.get_object_or_404(self.get_events(), pk=self.kwargs["event_id"])


class DoorMixin(OrganizerMixin):
    """For the organizer and the helpers of the event."""

    def get_events(self):
        return services.events_open_at_door_to(self.request.user)


class EventListView(OrganizerMixin, generics.ListCreateAPIView):
    pagination_class = Pagination

    def perform_create(self, serializer):
        serializer.instance = services.create_event(
            self.request.user, **serializer.validated_data
        )


class EventDetailView(OrganizerMixin, generics.RetrieveUpdateDestroyAPIView):
    def perform_update(self, serializer):
        serializer.instance = services.update_event(
            serializer.instance, **serializer.validated_data
        )

    def perform_destroy(self, event):
        services.delete_event(event)


class EventActionView(OrganizerMixin, generics.GenericAPIView):
    """Publish or cancel. The URL chooses which service runs."""

    service = None

    def post(self, request, event_id):
        event = self.service(self.get_object())
        return Response(self.get_serializer(event).data)


class TicketTypeMixin(OrganizerMixin):
    serializer_class = TicketTypeSerializer
    lookup_url_kwarg = "ticket_type_id"

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return TicketType.objects.none()
        return self.get_event().ticket_types.all()


class TicketTypeListView(TicketTypeMixin, generics.ListCreateAPIView):
    def perform_create(self, serializer):
        serializer.instance = services.save_ticket_type(
            self.get_event(), **serializer.validated_data
        )


class TicketTypeDetailView(TicketTypeMixin, generics.RetrieveUpdateDestroyAPIView):
    def perform_update(self, serializer):
        serializer.instance = services.save_ticket_type(
            self.get_event(), serializer.instance, **serializer.validated_data
        )

    def perform_destroy(self, ticket_type):
        services.delete_ticket_type(ticket_type)


@extend_schema(
    parameters=[OpenApiParameter("status", str, enum=Order.Status.values)]
)
class OrderListView(OrganizerMixin, generics.ListAPIView):
    """Who ordered, who still has to pay and who is waiting."""

    serializer_class = OrganizerOrderSerializer
    pagination_class = Pagination

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        found = self.get_event().orders.exclude(status=Order.Status.NEW)
        wanted = self.request.query_params.get("status")
        if wanted in Order.Status.values:
            found = found.filter(status=wanted)
        return found.prefetch_related("items__ticket_type")


class HelperListView(OrganizerMixin, generics.ListCreateAPIView):
    serializer_class = HelperSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return EventHelper.objects.none()
        return self.get_event().helpers.all()

    def perform_create(self, serializer):
        serializer.instance = services.add_helper(
            self.get_event(), serializer.validated_data["email"]
        )


class HelperDetailView(OrganizerMixin, generics.DestroyAPIView):
    serializer_class = HelperSerializer
    lookup_url_kwarg = "helper_id"

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return EventHelper.objects.none()
        return self.get_event().helpers.all()


def safe_cell(value):
    """A cell starting with = + - @ would run as a formula in Excel."""
    text = str(value if value is not None else "")
    return f"'{text}" if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


class GuestExportView(OrganizerMixin, generics.GenericAPIView):
    """The whole guest list as a file. Only for the organizer, not helpers."""

    @extend_schema(responses={(200, "text/csv"): OpenApiTypes.STR})
    def get(self, request, event_id):
        event = self.get_event()
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="guests-{event.slug}.csv"'
        response.write("\ufeff")  # So that Excel shows every language correctly
        writer = csv.writer(response)
        writer.writerow(["Name", "Email", "Ticket", "Status", "Joined", "Checked in"])
        for guest in event.registrations.select_related("ticket_type"):
            times = [
                f"{event.in_local_time(time):%Y-%m-%d %H:%M}" if time else ""
                for time in (guest.created_at, guest.checked_in_at)
            ]
            row = [
                guest.name,
                guest.email,
                guest.ticket_type.name,
                guest.get_status_display(),
                *times,
            ]
            writer.writerow([safe_cell(cell) for cell in row])
        return response


# Organizer and helpers


class HelpedEventsView(generics.ListAPIView):
    """Events where I am a helper."""

    permission_classes = [IsAuthenticated, IsVerifiedUser]
    serializer_class = HelpedEventSerializer
    pagination_class = Pagination

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Event.objects.none()
        return services.events_helped_by(self.request.user)


@extend_schema(
    parameters=[
        OpenApiParameter("search", str, description="Part of a name or email"),
        OpenApiParameter("status", str, enum=Registration.Status.values),
        OpenApiParameter("checked_in", bool),
    ]
)
class GuestListView(DoorMixin, generics.ListAPIView):
    serializer_class = GuestSerializer
    pagination_class = Pagination

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Registration.objects.none()
        guests = self.get_event().registrations.select_related("ticket_type")
        options = self.request.query_params
        search = options.get("search", "").replace("\x00", "").strip()
        if search:
            guests = guests.filter(Q(name__icontains=search) | Q(email__icontains=search))
        if options.get("status") in Registration.Status.values:
            guests = guests.filter(status=options["status"])
        if options.get("checked_in") in ("true", "false"):
            guests = guests.filter(checked_in_at__isnull=options["checked_in"] == "false")
        return guests


class CheckInView(DoorMixin, generics.GenericAPIView):
    serializer_class = CheckInSerializer

    def post(self, request, event_id):
        event = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        guest = services.check_in(event, **serializer.validated_data)
        return Response(GuestSerializer(guest).data)


# Guest (no account needed)


@extend_schema(
    parameters=[
        OpenApiParameter("search", str, description="Words in the title, venue or city"),
        OpenApiParameter("category", str, enum=Event.Category.values),
        OpenApiParameter("format", str, enum=Event.Format.values),
        OpenApiParameter("city", str),
        OpenApiParameter("free", bool),
        OpenApiParameter("starts_after", OpenApiTypes.DATETIME),
        OpenApiParameter("starts_before", OpenApiTypes.DATETIME),
    ]
)
class DiscoverView(generics.ListAPIView):
    """Public events that have not ended, soonest first."""

    permission_classes = [AllowAny]
    serializer_class = FoundEventSerializer
    pagination_class = Pagination

    def option(self, name):
        return self.request.query_params.get(name, "").replace("\x00", "").strip()[:100]

    def time(self, name):
        text = self.option(name)
        if not text:
            return None
        try:
            time = parse_datetime(text.replace(" ", "+"))  # "+" in a URL is a space
        except ValueError:
            time = None
        if time is None:
            raise ValidationError({name: "Use a time such as 2027-01-31T18:00:00Z."})
        return make_aware(time) if is_naive(time) else time

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Event.objects.none()
        found = services.events_in_search().annotate(
            from_price=Min("ticket_types__price")
        )
        for word in self.option("search").split()[:5]:
            found = found.filter(
                Q(title__icontains=word)
                | Q(venue__icontains=word)
                | Q(city__icontains=word)
            )
        for name in ("category", "format"):
            if self.option(name):
                found = found.filter(**{name: self.option(name)})
        if self.option("city"):
            found = found.filter(city__iexact=self.option("city"))
        if self.option("free") in ("true", "false"):
            free = Q(from_price=0)
            found = found.filter(free if self.option("free") == "true" else ~free)
        if after := self.time("starts_after"):
            found = found.filter(starts_at__gte=after)
        if before := self.time("starts_before"):
            found = found.filter(starts_at__lte=before)
        return found.order_by("starts_at", "id")


class PublicEventView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = PublicEventDetailSerializer
    queryset = Event.objects.exclude(status=Event.Status.DRAFT)
    lookup_field = "slug"


class JoinView(generics.GenericAPIView):
    permission_classes = [AllowAny]
    serializer_class = JoinSerializer
    queryset = PublicEventView.queryset
    lookup_field = "slug"
    throttle_scope = "join"
    waitlist = False

    def post(self, request, slug):
        event = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        orders.place_order(event, waitlist=self.waitlist, **serializer.validated_data)
        return Response(
            {"message": "Check your email. You need the link in it to continue."},
            status=status.HTTP_202_ACCEPTED,
        )


class OrderView(generics.GenericAPIView):
    """For the guest who has the order code from the email."""

    permission_classes = [AllowAny]
    serializer_class = OrderSerializer

    def get(self, request, code):
        return Response(self.get_serializer(orders.get_order(code)).data)


class MyOrdersView(generics.ListAPIView):
    """Everything I ordered with the email of my account."""

    permission_classes = [IsAuthenticated, IsVerifiedUser]
    serializer_class = MyOrderSerializer
    pagination_class = Pagination

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        return orders.orders_of(self.request.user)


def confirm(code, waitlist):
    """Returns the payment page if the order has to be paid, otherwise None."""
    from payments.services import start_checkout

    order = orders.confirm_order(code, waitlist=waitlist)
    if order.status == Order.Status.PAYING:
        return start_checkout(order)
    return None


class ConfirmOrderView(generics.GenericAPIView):
    """Send the guest to `checkout_url` if there is one."""

    permission_classes = [AllowAny]
    serializer_class = ConfirmOrderSerializer
    throttle_scope = "join"

    @extend_schema(responses=OrderSerializer)
    def post(self, request, code):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        checkout_url = confirm(code, serializer.validated_data["waitlist"])
        return Response(
            OrderSerializer(
                orders.get_order(code),
                context={"request": request, "checkout_url": checkout_url},
            ).data
        )


class CancelOrderView(generics.GenericAPIView):
    permission_classes = [AllowAny]
    serializer_class = MessageSerializer

    def post(self, request, code):
        orders.cancel_order(code)
        return Response({"message": CANCELLED})


class OrderPageView(APIView):
    """The page behind the link in the emails, until there is a frontend.

    Opening it changes nothing, because email programs open links by
    themselves. Only the buttons do.
    """

    authentication_classes = []  # The secret code is the only key.
    permission_classes = [AllowAny]
    renderer_classes = [TemplateHTMLRenderer]
    throttle_scope = "join"

    def get_throttles(self):
        # Reloading the page is free, only the buttons are limited.
        found = super().get_throttles()
        if self.request.method == "GET":
            found = [t for t in found if not isinstance(t, ScopedRateThrottle)]
        return found

    def page(self, code, error=None):
        data = {"error": error.detail if error else None}
        try:
            order = orders.get_order(code)
            data["order"] = order
            data["has_tickets"] = order.status == Order.Status.CONFIRMED
            data["offer_waitlist"] = isinstance(error, EventFullError)
        except EventError as missing:
            error = missing
            data["error"] = missing.detail
        return Response(
            data,
            template_name="events/order_page.html",
            status=error.status_code if error else status.HTTP_200_OK,
            headers={"Cache-Control": "no-store"},
        )

    @extend_schema(exclude=True)
    def get(self, request, code):
        return self.page(code)

    @extend_schema(exclude=True)
    def post(self, request, code):
        action = request.data.get("action")
        try:
            if action == "cancel":
                orders.cancel_order(code)
            elif action in ("confirm", "waitlist"):
                checkout_url = confirm(code, action == "waitlist")
                if checkout_url:
                    return HttpResponseRedirect(checkout_url, status=303)
        except APIException as error:
            return self.page(code, error)
        return HttpResponseRedirect(request.path, status=303)


class TicketView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = TicketSerializer
    queryset = Registration.objects.select_related("event", "ticket_type")
    lookup_field = "ticket_code"


class CancelTicketView(generics.GenericAPIView):
    permission_classes = [AllowAny]
    serializer_class = MessageSerializer

    def post(self, request, ticket_code):
        orders.cancel_ticket(ticket_code)
        return Response({"message": CANCELLED})
