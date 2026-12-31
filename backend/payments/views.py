from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from events.views import OrganizerMixin
from payments import services
from payments.serializers import SalesSerializer


class StripeWebhookView(APIView):
    """Stripe calls this. The signature check replaces the login."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []  # Stripe must always get through.

    @extend_schema(exclude=True)
    def post(self, request):
        services.handle_webhook(
            request.body, request.headers.get("Stripe-Signature", "")
        )
        return Response({"received": True})


class SalesView(OrganizerMixin, generics.GenericAPIView):
    """Only for the organizer, not helpers."""

    serializer_class = SalesSerializer

    def get(self, request, event_id):
        return Response(self.get_serializer(services.sales(self.get_event())).data)
