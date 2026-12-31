from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from verification import services
from verification.choices import VerificationPurpose
from verification.serializers import CodeSerializer, VerificationIdSerializer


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


class CodeView(generics.GenericAPIView):
    """Base for the two views below. The URL sets `purpose`, so that a code
    from one flow never works in another."""

    purpose = None
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def read(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user if request.user.is_authenticated else None
        return {**serializer.validated_data, "purpose": self.purpose, "actor": user}


class ConfirmCodeView(CodeView):
    serializer_class = CodeSerializer

    def post(self, request):
        verification = services.confirm(**self.read(request))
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


class ResendCodeView(CodeView):
    serializer_class = VerificationIdSerializer

    def post(self, request):
        return sent_response(*services.resend(**self.read(request)))
