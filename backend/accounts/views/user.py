from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import update_last_login
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from accounts.serializers import (
    LoginSerializer,
    LogoutSerializer,
    RegistrationSerializer,
    UserSerializer,
)
from verification import services
from verification.choices import VerificationMethod, VerificationPurpose
from verification.exceptions import RateLimitError
from verification.serializers import VerificationSerializer
from verification.views import tokens_for


def start_account_verification(user, request):
    return services.start(
        user=user,
        method=VerificationMethod.EMAIL if user.email else VerificationMethod.SMS,
        purpose=VerificationPurpose.ACCOUNT_VERIFY,
        identifier=user.email or user.phone,
        request=request,
    )


class RegistrationView(generics.GenericAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        verification, code_sent = start_account_verification(user, request)
        return Response(
            {
                "message": "User registered successfully. Please verify your account.",
                "user": UserSerializer(user).data,
                "verification": VerificationSerializer(verification).data,
                "code_sent": code_sent,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(generics.GenericAPIView):
    serializer_class = LoginSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = User.objects.find(email=data.get("email"), phone=data.get("phone"))
        if user is None:
            make_password(data["password"])  # Same response time as a real account.
        if user is None or not user.check_password(data["password"]) or not user.is_active:
            return Response(
                {"detail": "Invalid credentials.", "code": "invalid_credentials"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_verified:
            # The password was right, so send a fresh code to continue with.
            body = {"detail": "Please verify your account.", "code": "unverified"}
            try:
                verification, body["code_sent"] = start_account_verification(user, request)
                body["verification_id"] = verification.id
            except RateLimitError as error:
                body["detail"] = str(error.detail)
                body["code_sent"] = False
            return Response(body, status=status.HTTP_403_FORBIDDEN)
        update_last_login(None, user)
        return Response({**tokens_for(user), "user": UserSerializer(user).data})


class LogoutView(generics.GenericAPIView):
    serializer_class = LogoutSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data["refresh"])
        except TokenError:
            token = None
        if token is None or str(token.get("user_id")) != str(request.user.pk):
            return Response(
                {"detail": "Invalid refresh token."}, status=status.HTTP_400_BAD_REQUEST
            )
        token.blacklist()
        return Response({"detail": "Successfully logged out."})


class UserDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user
