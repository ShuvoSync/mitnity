import csv

from django.db.models import Q
from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsVerifiedUser
from events import services
from events.models import Event, EventHelper, Registration
from events.serializers import (
    CheckInSerializer,
    EventSerializer,
    GuestSerializer,
    HelpedEventSerializer,
    HelperSerializer,
    JoinSerializer,
    MessageSerializer,
    PublicEventSerializer,
    TicketSerializer,
)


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
        writer.writerow(["Name", "Email", "Status", "Joined", "Checked in"])
        for guest in event.registrations.iterator():
            times = [
                f"{event.in_local_time(time):%Y-%m-%d %H:%M}" if time else ""
                for time in (guest.created_at, guest.checked_in_at)
            ]
            row = [guest.name, guest.email, guest.get_status_display(), *times]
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
        guests = self.get_event().registrations.all()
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


class PublicEventView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = PublicEventSerializer
    queryset = Event.objects.exclude(status=Event.Status.DRAFT)
    lookup_field = "slug"


class JoinView(generics.GenericAPIView):
    permission_classes = [AllowAny]
    serializer_class = JoinSerializer
    queryset = PublicEventView.queryset
    lookup_field = "slug"
    throttle_scope = "join"

    def post(self, request, slug):
        event = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self.answer(event, serializer.validated_data)

    def answer(self, event, data):
        services.join(event, **data)
        wanted = "a link to pay for your ticket" if event.is_paid else "your ticket"
        return Response(
            {"message": f"Check your email for {wanted}."},
            status=status.HTTP_202_ACCEPTED,
        )


class WaitlistView(JoinView):
    """For a full event. JoinView answers event_full first."""

    def answer(self, event, data):
        services.join_waitlist(event, **data)
        return Response(
            {"message": "We will email you if a place becomes free."},
            status=status.HTTP_202_ACCEPTED,
        )


class TicketView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = TicketSerializer
    queryset = Registration.objects.select_related("event")
    lookup_field = "ticket_code"


class CancelTicketView(generics.GenericAPIView):
    permission_classes = [AllowAny]
    serializer_class = MessageSerializer

    def post(self, request, ticket_code):
        services.cancel_registration(ticket_code)
        return Response({"message": "Cancelled. If you paid, your money will be returned."})
