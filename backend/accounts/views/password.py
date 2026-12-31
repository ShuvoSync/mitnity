from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from accounts.models import User
from accounts.serializers import (
    ForgotPasswordSerializer,
    PasswordChangeSerializer,
    ResetPasswordSerializer,
)
from verification import services
from verification.choices import VerificationMethod, VerificationPurpose
from verification.views import sent_response


class ChangePasswordView(generics.GenericAPIView):
    serializer_class = PasswordChangeSerializer
    permission_classes = [IsAuthenticated]
    throttle_scope = "auth"

    def put(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.user.set_new_password(serializer.validated_data["new_password"])
        return Response({"message": "Password changed. Please log in again."})


class ForgotPasswordView(generics.GenericAPIView):
    """Step 1: send a code. The answer never reveals whether the account exists."""

    serializer_class = ForgotPasswordSerializer
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data.get("email")
        phone = serializer.validated_data.get("phone")
        user = User.objects.find(email=email, phone=phone)
        verification, code_sent = services.start(
            user=user if user and user.is_active else None,
            method=VerificationMethod.EMAIL if email else VerificationMethod.SMS,
            purpose=VerificationPurpose.FORGOT_PASSWORD,
            identifier=email or phone,
            request=request,
        )
        return sent_response(
            verification, code_sent, "If this account exists, we sent a code to it."
        )


class ResetPasswordView(generics.GenericAPIView):
    """Step 3: set the password with the reset_token from the verify step."""

    serializer_class = ResetPasswordSerializer
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.reset_password(
            serializer.validated_data["reset_token"],
            serializer.validated_data["new_password"],
        )
        return Response({"message": "Password reset. You can now log in."})
