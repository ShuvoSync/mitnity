from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from accounts.models import User
from accounts.serializers.user import (
    RegistrationSerializer,
    UserSerializer,
    LogoutSerializer,
    LoginSerializer
)
from verification.serializers import VerificationSerializer
from django.contrib.auth import authenticate
from django.utils.translation import gettext_lazy as _

class RegistrationView(generics.CreateAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = serializer.save()
        
        # Extract user and verification from result
        user = result['user']
        verification = result['verification']
        
        return Response({
            "message": _("User registered successfully. Please verify your account."),
            "user": UserSerializer(user).data,
            "verification": VerificationSerializer(verification).data
        }, status=status.HTTP_201_CREATED)

class UserDetailView(generics.RetrieveUpdateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        
        try:
            serializer.is_valid(raise_exception=True)
        except Exception as e:
            return Response({
                "error": str(e),
                "detail": "Login failed. Please check your credentials."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        user = authenticate(
            request,
            username=serializer.validated_data.get('email') or serializer.validated_data.get('phone'),
            password=request.data.get('password')
        )
        
        if not user:
            return Response(
                {"detail": "Invalid credentials."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        refresh = RefreshToken.for_user(user)
        return Response({
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user": UserSerializer(user).data
        })

class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = LogoutSerializer

    def post(self, request):
        try:
            refresh_token = request.data.get("refresh")
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
            
            # Additional cleanup if needed
            request.user.auth_token.delete()  # If using TokenAuthentication
            
            return Response(
                {"detail": "Successfully logged out."},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"detail": "Logout failed.", "error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )