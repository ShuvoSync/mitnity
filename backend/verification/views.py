from django.shortcuts import get_object_or_404
from rest_framework import status, generics
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils.translation import gettext_lazy as _
from rest_framework.exceptions import ValidationError
import logging
from django.utils import timezone
from django.contrib.auth import login

from verification.models import Verification
from verification.exceptions import VerificationError, RateLimitError
from verification.serializers import (
    VerificationSerializer,
    VerifyCodeSerializer,
    ResendVerificationSerializer,
    ChangeMethodSerializer
)
from verification.utils.verification_manager import VerificationManager
from verification.choices import VerificationPurpose, VerificationMethod, VerificationStatus
from verification.utils.code_manager import CodeManager
from verification.utils.limiter import RateLimiter
from verification.utils.security import SecurityManager
from communication.notifier import send_verification
from django.conf import settings

logger = logging.getLogger(__name__)

class InitiateVerificationView(generics.CreateAPIView):
    """
    Initiate a verification process for various purposes.
    The purpose is determined by the URL.
    """
    serializer_class = VerificationSerializer
    
    def get_permissions(self):
        """
        Get permissions based on verification purpose:
        - Non-authenticated purposes (password reset, account verify): AllowAny
        - All other purposes: IsAuthenticated
        """
        purpose = self.kwargs.get('purpose')
        try:
            verification_purpose = VerificationPurpose(purpose)
            if verification_purpose in [
                VerificationPurpose.FORGOT_PASSWORD,
                VerificationPurpose.ACCOUNT_VERIFY,
                # Add more non-authenticated purposes here
            ]:
                return [AllowAny()]
        except ValueError:
            pass
        return [IsAuthenticated()]
    
    def create(self, request, *args, **kwargs):
        try:
            purpose = self.kwargs.get('purpose')
            
            # Convert string purpose to enum
            try:
                verification_purpose = VerificationPurpose(purpose)
            except ValueError:
                return Response(
                    {'error': _('Invalid verification purpose.')},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Validate purpose-specific requirements
            if not request.user.is_authenticated and verification_purpose not in [
                VerificationPurpose.FORGOT_PASSWORD,
                VerificationPurpose.ACCOUNT_VERIFY,
                # Add more non-authenticated purposes here
            ]:
                return Response(
                    {'error': _('Authentication required.')},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            # Get verification method from request data
            try:
                method = VerificationMethod(request.data.get('method'))
            except (TypeError, ValueError):
                return Response(
                    {'error': _('Valid verification method (email/sms) is required.')},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Create verification
            verification = VerificationManager.create_verification(
                user=request.user if request.user.is_authenticated else None,
                method=method,
                purpose=verification_purpose,
                request=request
            )
            
            return Response({
                'message': _('Verification code sent successfully.'),
                'verification_id': verification.id,
                'expires_at': verification.expires_at
            }, status=status.HTTP_201_CREATED)
            
        except RateLimitError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        except ValidationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Failed to initiate verification: {str(e)}")
            return Response(
                {'error': _('Failed to initiate verification.')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    


class VerifyCodeView(generics.CreateAPIView):
    """
    Verify a code for any verification purpose.
    This is the main verification endpoint that handles all verification types.
    """
    permission_classes = [AllowAny]
    serializer_class = VerifyCodeSerializer
    
    def get_object(self):
        """Get verification object"""
        verification_id = self.kwargs.get('verification_id')
        return get_object_or_404(Verification, id=verification_id)
    
    def create(self, request, *args, **kwargs):
        try:
            verification = self.get_object()
            
            # Check throttling for failed attempts
            identifier = verification.user.id if verification.user else request.META.get('REMOTE_ADDR')
            # SecurityManager.check_throttle('failed_attempts', identifier, request)
            
            # Check if verification instance has attempts left
            if not verification.has_attempts_left:
                return Response({
                    'error': _('Maximum verification attempts reached. Please create a new verification.'),
                    'attempts_left': 0,
                    'max_attempts_reached': True,
                    'attempt_summary': verification.get_attempt_summary()
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Validate code format
            serializer = self.get_serializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            code = serializer.validated_data['code']

            if verification.is_verified:
                return Response(
                    {'error': _('This verification is already completed.')}, 
                    status=status.HTTP_400_BAD_REQUEST
                )

            if verification.status == VerificationStatus.CANCELLED:
                return Response(
                    {'error': _('This verification has been cancelled.')}, 
                    status=status.HTTP_400_BAD_REQUEST
                )

            if verification.is_expired:
                return Response(
                    {'error': _('This verification code has expired. Please request a new code.')}, 
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Record attempt with all request data
            attempt_data = verification.record_attempt_data(
                code=code,
                data=request.data,
                request=request
            )

            # If this attempt maxed out the verification, return error
            if not verification.has_attempts_left:
                return Response({
                    'error': _('Maximum verification attempts reached. Please create a new verification.'),
                    'attempts_left': 0,
                    'max_attempts_reached': True,
                    'attempt_summary': verification.get_attempt_summary()
                }, status=status.HTTP_400_BAD_REQUEST)

            # Verify the code
            if CodeManager.verify_code(str(verification.id), code):
                verification.is_verified = True
                verification.verified_at = timezone.now()
                verification.status = VerificationStatus.VERIFIED
                verification.mark_attempt_successful()  # Mark this attempt as successful
                verification.save(update_fields=['is_verified', 'verified_at', 'status'])

                # Clear attempt counter after successful verification
                CodeManager.delete_attempts(str(verification.id))

                # Handle successful verification based on purpose
                response_data = self.handle_successful_verification(verification)
                
                # Add attempt summary to response
                if response_data is None:
                    response_data = {}
                response_data['attempt_summary'] = verification.get_attempt_summary()
                
                return Response(
                    response_data or {'message': _('Verification successful.')},
                    status=status.HTTP_200_OK
                )
            else:
                # If verification fails, record the failed attempt
                # SecurityManager.record_attempt('failed_attempts', identifier, request)
                
                attempts_left = CodeManager.get_attempts_left(str(verification.id))
                if attempts_left == 0:
                    verification.status = VerificationStatus.FAILED
                    verification.save(update_fields=['status'])
                
                return Response({
                    'error': _('Invalid verification code.'),
                    'attempts_left': attempts_left,
                    'verification_attempts_left': verification.attempts_left,
                    'attempt_summary': verification.get_attempt_summary()
                }, status=status.HTTP_400_BAD_REQUEST)

        except RateLimitError as e:
            return Response({'error': str(e)}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        except Exception as e:
            logger.error(f"Failed to verify code: {str(e)}")
            return Response(
                {'error': _('Failed to verify code.')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def handle_successful_verification(self, verification):
        """Handle successful verification based on purpose"""
        if verification.purpose == VerificationPurpose.ACCOUNT_VERIFY:
            if verification.user:
                # Auto login the user after successful verification
                login(self.request, verification.user)
                return {
                    'message': _('Account verified successfully. You are now logged in.'),
                    'token': self.get_auth_token(verification.user)
                }
        elif verification.purpose == VerificationPurpose.PASSWORD_RESET:
            return {
                'message': _('Password reset verification successful.'),
                'verification_id': verification.id
            }
        elif verification.purpose == VerificationPurpose.EMAIL_CHANGE:
            return {
                'message': _('Email verification successful.'),
                'verification_id': verification.id,
                'new_email': verification.contact
            }
        elif verification.purpose == VerificationPurpose.PHONE_CHANGE:
            return {
                'message': _('Phone verification successful.'),
                'verification_id': verification.id,
                'new_phone': verification.contact
            }
        
        return None

    def get_auth_token(self, user):
        """Get authentication token for user"""
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user)
        return {
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }

class ResendVerificationView(generics.CreateAPIView):
    """
    Resend verification code.
    No request body needed - uses existing verification details.
    """
    permission_classes = [AllowAny]
    serializer_class = ResendVerificationSerializer
    
    def get_object(self):
        """Get verification object"""
        verification_id = self.kwargs.get('verification_id')
        return get_object_or_404(Verification, id=verification_id)
    
    def create(self, request, *args, **kwargs):
        try:
            verification = self.get_object()
            
            # Validate resend request
            serializer = self.get_serializer(data={})
            serializer.context['verification'] = verification
            serializer.is_valid(raise_exception=True)
            
            # Generate new code
            code = CodeManager.generate_code(verification.id)
            
            # Reset attempts counter
            CodeManager.reset_attempts(str(verification.id))
            
            # Update verification status and expiry
            verification.status = VerificationStatus.PENDING
            expiry_minutes = VerificationManager.get_expiry_minutes(verification.purpose)
            verification.expires_at = timezone.now() + timezone.timedelta(minutes=expiry_minutes)
            verification.save(update_fields=['status', 'expires_at'])
            
            # Send the verification
            send_result = send_verification(verification_id=verification.id, code=code)
            if send_result and send_result.get('status') == 'error':
                return Response(
                    {'error': send_result.get('message', _('Failed to send verification code.'))},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            expires_in = int((verification.expires_at - timezone.now()).total_seconds())
            
            return Response({
                'message': _('Verification code sent successfully.'),
                'expires_in': expires_in,
                'attempts_left': CodeManager.MAX_ATTEMPTS
            })
            
        except RateLimitError as e:
            return Response({'error': str(e)}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        except Exception as e:
            logger.error(f"Failed to resend verification: {str(e)}")
            return Response(
                {'error': str(e) if hasattr(e, 'detail') else _('Failed to resend verification.')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class EmailChangeVerificationView(generics.CreateAPIView):
    """Handle email change verification"""
    def get_verification_method(self):
        return VerificationMethod.EMAIL
        
    def get_verification_purpose(self):
        return VerificationPurpose.EMAIL_CHANGE
    
    def get_extra_data(self, request):
        return {'identifier': request.data.get('new_email')}

class PhoneChangeVerificationView(generics.CreateAPIView):
    """Handle phone change verification"""
    def get_verification_method(self):
        return VerificationMethod.SMS
        
    def get_verification_purpose(self):
        return VerificationPurpose.PHONE_CHANGE
    
    def get_extra_data(self, request):
        return {'identifier': request.data.get('new_phone')}

class PasswordResetVerificationView(generics.CreateAPIView):
    """Handle password reset verification"""    
    def get_verification_method(self):
        return VerificationMethod.EMAIL
        
    def get_verification_purpose(self):
        return VerificationPurpose.FORGOT_PASSWORD
    
    def get_extra_data(self, request):
        return {'identifier': request.data.get('email')}

class VerificationStatusView(generics.RetrieveAPIView):
    """
    Get verification status and details.
    Returns verification object with current status, attempts left, and expiry information.
    """
    permission_classes = [AllowAny]
    serializer_class = VerificationSerializer
    
    def get_object(self):
        """Get verification object"""
        verification_id = self.kwargs.get('verification_id')
        return get_object_or_404(Verification, id=verification_id)
    
    def retrieve(self, request, *args, **kwargs):
        try:
            verification = self.get_object()
            attempts_left = CodeManager.get_attempts_left(str(verification.id))
            
            response_data = {
                'verification': self.get_serializer(verification).data,
                'attempts_left': attempts_left,
                'is_expired': verification.is_expired,
                'expires_at': verification.expires_at,
                'status': verification.status,
                'is_verified': verification.is_verified
            }
            
            # Add purpose-specific data
            if verification.is_verified:
                if verification.purpose == VerificationPurpose.EMAIL_CHANGE:
                    response_data['new_email'] = verification.contact
                elif verification.purpose == VerificationPurpose.PHONE_CHANGE:
                    response_data['new_phone'] = verification.contact
            
            return Response(response_data)
            
        except Exception as e:
            logger.error(f"Failed to get verification status: {str(e)}")
            return Response(
                {'error': _('Failed to get verification status.')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class ChangeMethodView(generics.CreateAPIView):
    """
    Change verification method (email/SMS) for an existing verification.
    Only available for password reset and contact change verifications.
    """
    permission_classes = [AllowAny]
    serializer_class = ChangeMethodSerializer
    
    def get_object(self):
        """Get verification object"""
        verification_id = self.kwargs.get('verification_id')
        return get_object_or_404(Verification, id=verification_id)
    
    def create(self, request, *args, **kwargs):
        try:
            verification = self.get_object()
            
            # Add verification to serializer context
            serializer = self.get_serializer(data=request.data)
            serializer.context['verification'] = verification
            serializer.context['request'] = request
            serializer.is_valid(raise_exception=True)
            
            # Store old method for rollback
            old_method = verification.verification_method
            old_contact = verification.contact
            
            try:
                # Update verification method and contact
                verification.verification_method = serializer.validated_data['method']
                verification.contact = serializer.validated_data['contact']
                verification.save(update_fields=['verification_method', 'contact'])
                
                # Generate and send new code
                code = CodeManager.generate_code(verification.id)
                send_verification(verification_id=verification.id, code=code)
                
                # Reset attempts counter
                CodeManager.reset_attempts(str(verification.id))
                
                expires_in = int((verification.expires_at - timezone.now()).total_seconds())
                
                return Response({
                    'message': _('Verification method changed successfully.'),
                    'verification': VerificationSerializer(verification).data,
                    'expires_in': expires_in,
                    'attempts_left': CodeManager.MAX_ATTEMPTS
                })
                
            except Exception as e:
                # Rollback on failure
                verification.verification_method = old_method
                verification.contact = old_contact
                verification.save(update_fields=['verification_method', 'contact'])
                raise e
            
        except Exception as e:
            logger.error(f"Failed to change verification method: {str(e)}")
            return Response(
                {'error': str(e) if hasattr(e, 'detail') else _('Failed to change verification method.')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
