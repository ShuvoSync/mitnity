from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from verification import services
from verification.choices import VerificationPurpose
from verification.models import Verification
from verification.serializers import (
    CodeSerializer,
    EmptySerializer,
    VerificationCodeSerializer,
    VerificationIdSerializer,
    VerificationSerializer,
)


def tokens_for(user):
    refresh = RefreshToken.for_user(user)
    return {"refresh": str(refresh), "access": str(refresh.access_token)}


def sent_response(verification, code_sent, message="Verification code sent."):
    if not code_sent:
        return Response(
            {
                "detail": "We could not send the code. Please try again shortly.",
                "verification_id": verification.id,
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return Response(
        {
            "message": message,
            "verification_id": verification.id,
            "expires_at": verification.expires_at,
        }
    )


class ConfirmMixin:
    """`purposes` limits which verifications a URL accepts (None means any)."""

    purposes = None
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def get_actor(self):
        user = self.request.user
        return user if user.is_authenticated else None

    def confirm(self, verification_id, code):
        verification = services.confirm(
            verification_id, code, purposes=self.purposes, actor=self.get_actor()
        )
        data = {
            "message": "Verified successfully.",
            "verification_id": verification.id,
            "purpose": verification.purpose,
        }
        if verification.purpose == VerificationPurpose.ACCOUNT_VERIFY:
            if verification.user.is_active:
                data["token"] = tokens_for(verification.user)
        elif verification.purpose == VerificationPurpose.FORGOT_PASSWORD:
            data["reset_token"] = services.make_reset_token(verification)
        return Response(data)

    def resend(self, verification_id):
        return sent_response(
            *services.resend(
                verification_id, purposes=self.purposes, actor=self.get_actor()
            )
        )


# URLs with the verification ID in the path
class VerifyCodeView(ConfirmMixin, generics.GenericAPIView):
    serializer_class = CodeSerializer

    def post(self, request, verification_id):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self.confirm(verification_id, serializer.validated_data["code"])


class ResendVerificationView(ConfirmMixin, generics.GenericAPIView):
    serializer_class = EmptySerializer

    def post(self, request, verification_id):
        return self.resend(verification_id)


class VerificationStatusView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = VerificationSerializer
    queryset = Verification.objects.all()
    lookup_url_kwarg = "verification_id"


# URLs with the verification ID in the request body
class ConfirmByBodyView(ConfirmMixin, generics.GenericAPIView):
    serializer_class = VerificationCodeSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self.confirm(**serializer.validated_data)


class ResendByBodyView(ConfirmMixin, generics.GenericAPIView):
    serializer_class = VerificationIdSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self.resend(serializer.validated_data["verification_id"])
