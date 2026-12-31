from django.http import HttpResponseRedirect
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from events.serializers import MessageSerializer
from events.views import OrganizerMixin
from payments import services
from payments.serializers import SalesSerializer


class PayView(APIView):
    """The link in the email. Sends the guest to the payment page."""

    permission_classes = [AllowAny]
    throttle_scope = "join"

    @extend_schema(responses={302: None})
    def get(self, request, ticket_code):
        return HttpResponseRedirect(services.start_checkout(ticket_code))


class PaymentDoneView(generics.GenericAPIView):
    """Shown after the payment page until there is a frontend. Proves nothing."""

    permission_classes = [AllowAny]
    serializer_class = MessageSerializer

    def get(self, request):
        return Response(
            {"message": "Thank you. If you paid, your ticket is on its way by email."}
        )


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
