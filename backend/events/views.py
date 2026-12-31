from rest_framework import generics, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsVerifiedUser
from events import services
from events.models import Event, Registration
from events.serializers import (
    CheckInSerializer,
    EventSerializer,
    GuestSerializer,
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

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Event.objects.none()
        return services.events_managed_by(self.request.user)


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


class GuestListView(OrganizerMixin, generics.ListAPIView):
    serializer_class = GuestSerializer
    pagination_class = Pagination

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Registration.objects.none()
        event = generics.get_object_or_404(
            super().get_queryset(), pk=self.kwargs["event_id"]
        )
        return event.registrations.all()


class CheckInView(OrganizerMixin, generics.GenericAPIView):
    serializer_class = CheckInSerializer

    def post(self, request, event_id):
        event = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        guest = services.check_in(event, serializer.validated_data["ticket_code"])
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
        services.join(event, **serializer.validated_data)
        return Response(
            {"message": "Check your email for your ticket."},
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
        return Response({"message": "Your ticket is cancelled."})
