from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils.translation import gettext_lazy as _
from verification.choices import VerificationMethod, VerificationPurpose
from verification.utils.verification_manager import VerificationManager
from verification.exceptions import VerificationError
import logging

logger = logging.getLogger(__name__)

class VerifyEmailView(generics.CreateAPIView):
    """
    Verify email address
    
    POST /api/auth/verify-email/
    
    Request body:
    {
        "verification_id": "uuid",
        "code": "123456"
    }
    """
    permission_classes = [AllowAny]  # Allow both authenticated and non-authenticated
    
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
                'message': _('Email verified successfully.'),
                'verification_id': verification.id
            })
            
        except VerificationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Failed to verify email: {str(e)}")
            return Response(
                {'error': _('Failed to verify code.')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class ResendEmailVerificationView(generics.CreateAPIView):
    """
    Resend email verification code
    
    POST /api/auth/verify-email/resend/
    
    Request body:
    {
        "verification_id": "uuid"
    }
    """
    permission_classes = [AllowAny]  # Allow both authenticated and non-authenticated
    
    def create(self, request, *args, **kwargs):
        verification_id = request.data.get('verification_id')
        
        if not verification_id:
            return Response(
                {'error': _('Verification ID is required.')},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        try:
            verification = VerificationManager.get_verification(verification_id)
            
            if verification.purpose not in [
                VerificationPurpose.EMAIL_VERIFICATION,
                VerificationPurpose.EMAIL_CHANGE
            ]:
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
                'message': _('Verification code resent successfully.'),
                'verification_id': new_verification.id
            })
            
        except Exception as e:
            logger.error(f"Failed to resend verification code: {str(e)}")
            return Response(
                {'error': _('Failed to resend code.')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class ChangeEmailView(generics.CreateAPIView):
    """
    Request email change verification
    
    POST /api/auth/change-email/
    
    Request body:
    {
        "new_email": "newemail@example.com"
    }
    """
    permission_classes = [IsAuthenticated]
    
    def create(self, request, *args, **kwargs):
        new_email = request.data.get('new_email')
        
        if not new_email:
            return Response(
                {'error': _('New email is required.')},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        try:
            verification = VerificationManager.create_verification(
                user=request.user,
                method=VerificationMethod.EMAIL,
                purpose=VerificationPurpose.EMAIL_CHANGE,
                identifier=new_email,
                request=request
            )
            
            return Response({
                'message': _('Verification code sent successfully.'),
                'verification_id': verification.id
            })
            
        except Exception as e:
            logger.error(f"Failed to send verification code: {str(e)}")
            return Response(
                {'error': _('Failed to send verification code.')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

