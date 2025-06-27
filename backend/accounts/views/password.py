from rest_framework import generics, status, permissions
from accounts.models import User
from accounts.serializers import (
    PasswordChangeSerializer,
    ForgotPasswordSerializer,
    ResetPasswordSerializer,
)
from accounts.permissions import IsNotVerified, IsVerifiedUser
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.utils.translation import gettext_lazy as _
from verification.choices import VerificationMethod, VerificationPurpose
from verification.utils.verification_manager import VerificationManager
from verification.exceptions import VerificationError
import logging

logger = logging.getLogger(__name__)


# Password management views
class ChangePasswordView(generics.UpdateAPIView):
    serializer_class = PasswordChangeSerializer
    queryset = User.objects.all()
    permission_classes = [permissions.IsAuthenticated]


class ForgotPasswordView(generics.CreateAPIView):
    serializer_class = ForgotPasswordSerializer
    permission_classes = [permissions.AllowAny]


class ResetPasswordView(generics.CreateAPIView):
    serializer_class = ResetPasswordSerializer
    permission_classes = [permissions.AllowAny]


# # views.py
# class PasswordResetView(generics.CreateAPIView):
#     serializer_class = PasswordResetSerializer

#     def create(self, request, *args, **kwargs):
#         serializer = self.get_serializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         user = serializer.save()
#         return Response({"status": "success"})

class RequestPasswordResetView(generics.CreateAPIView):
    """
    Request password reset verification code
    
    POST /api/auth/reset-password/request/
    
    Request body:
    {
        "email": "user@example.com"
        OR
        "phone": "+1234567890"
    }
    """
    permission_classes = [AllowAny]
    
    def create(self, request, *args, **kwargs):
        email = request.data.get('email')
        phone = request.data.get('phone')
        
        if not email and not phone:
            return Response(
                {'error': _('Either email or phone is required.')},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        if email and phone:
            return Response(
                {'error': _('Only one of email or phone should be provided.')},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        try:
            # Determine method and identifier
            if email:
                method = VerificationMethod.EMAIL
                identifier = email
                # Check if user exists
                if not User.objects.filter(email=email).exists():
                    return Response(
                        {'error': _('No account found with this email.')},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            else:
                method = VerificationMethod.SMS
                identifier = phone
                # Check if user exists
                if not User.objects.filter(phone=phone).exists():
                    return Response(
                        {'error': _('No account found with this phone number.')},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            # Create verification
            verification = VerificationManager.create_verification(
                user=None,  # No user object needed for password reset
                method=method,
                purpose=VerificationPurpose.FORGOT_PASSWORD,
                identifier=identifier,
                request=request
            )
            
            return Response({
                'message': _('Password reset code sent successfully.'),
                'verification_id': verification.id
            })
            
        except Exception as e:
            logger.error(f"Failed to send password reset code: {str(e)}")
            return Response(
                {'error': _('Failed to send password reset code.')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class VerifyPasswordResetView(generics.CreateAPIView):
    """
    Verify password reset code
    
    POST /api/auth/reset-password/verify/
    
    Request body:
    {
        "verification_id": "uuid",
        "code": "123456"
    }
    """
    permission_classes = [AllowAny]
    
    def create(self, request, *args, **kwargs):
        verification_id = request.data.get('verification_id')
        code = request.data.get('code')
        
        if not verification_id or not code:
            return Response(
                {'error': _('Verification ID and code are required.')},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        try:
            verification = VerificationManager.confirm_verification(
                verification_id=verification_id,
                code=code,
                request=request
            )
            
            return Response({
                'message': _('Code verified successfully.'),
                'verification_id': verification.id
            })
            
        except VerificationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Failed to verify password reset code: {str(e)}")
            return Response(
                {'error': _('Failed to verify code.')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class ResendPasswordResetView(generics.CreateAPIView):
    """
    Resend password reset code
    
    POST /api/auth/reset-password/resend/
    
    Request body:
    {
        "verification_id": "uuid"
    }
    """
    permission_classes = [AllowAny]
    
    def create(self, request, *args, **kwargs):
        verification_id = request.data.get('verification_id')
        
        if not verification_id:
            return Response(
                {'error': _('Verification ID is required.')},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        try:
            verification = VerificationManager.get_verification(verification_id)
            
            if verification.purpose != VerificationPurpose.FORGOT_PASSWORD:
                return Response(
                    {'error': _('Invalid verification type.')},
                    status=status.HTTP_400_BAD_REQUEST
                )
                
            new_verification = VerificationManager.create_verification(
                user=verification.user,
                method=verification.verification_method,
                purpose=verification.purpose,
                identifier=verification.identifier,
                request=request
            )
            
            return Response({
                'message': _('Password reset code resent successfully.'),
                'verification_id': new_verification.id
            })
            
        except Exception as e:
            logger.error(f"Failed to resend password reset code: {str(e)}")
            return Response(
                {'error': _('Failed to resend code.')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
