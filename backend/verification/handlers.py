from django.utils import timezone
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from .choices import VerificationPurpose, VerificationMethod
from .exceptions import VerificationError
from communication.notifier import send_verification

class PostVerificationHandler:
    """
    Handles post-verification actions based on verification purpose
    """
    
    @classmethod
    def handle(cls, verification):
        """
        Handle post-verification actions based on purpose
        """
        handler_method = getattr(cls, f"_handle_{verification.purpose}", None)
        if handler_method:
            with transaction.atomic():
                handler_method(verification)
                
    @classmethod
    def _handle_account_verify(cls, verification):
        """Handle account verification completion"""
        user = verification.user
        if not user.is_verified:
            user.is_verified = True
            user.verified_at = timezone.now()
            user.save(update_fields=['is_verified', 'verified_at'])
            
    @classmethod
    def _handle_email_change(cls, verification):
        """Handle email change verification"""
        user = verification.user
        new_email = verification.identifier
        
        # Store old email for notification
        old_email = user.email
        
        # Update email
        user.email = new_email
        user.save(update_fields=['email'])
        
        # Send notifications
        if old_email:
            send_verification({
                'type': 'email_changed_notification',
                'to': old_email,
                'context': {
                    'user': user,
                    'new_email': new_email
                }
            })
            
    @classmethod
    def _handle_phone_change(cls, verification):
        """Handle phone number change verification"""
        user = verification.user
        new_phone = verification.identifier
        
        # Store old phone for notification
        old_phone = user.phone
        
        # Update phone
        user.phone = new_phone
        user.save(update_fields=['phone'])
        
        # Send notifications if old phone exists
        if old_phone:
            send_verification({
                'type': 'phone_changed_notification',
                'to': old_phone,
                'context': {
                    'user': user,
                    'new_phone': new_phone
                }
            })
            
    @classmethod
    def _handle_add_email(cls, verification):
        """Handle adding new email verification"""
        user = verification.user
        new_email = verification.identifier
        
        # Add email to user's additional emails if supported
        if hasattr(user, 'additional_emails'):
            user.additional_emails.create(email=new_email, is_verified=True)
        else:
            # If user doesn't have a primary email, make this the primary
            if not user.email:
                user.email = new_email
                user.save(update_fields=['email'])
            else:
                raise VerificationError("User already has a primary email and additional emails are not supported")
                
    @classmethod
    def _handle_add_phone(cls, verification):
        """Handle adding new phone verification"""
        user = verification.user
        new_phone = verification.identifier
        
        # Add phone to user's additional phones if supported
        if hasattr(user, 'additional_phones'):
            user.additional_phones.create(phone=new_phone, is_verified=True)
        else:
            # If user doesn't have a primary phone, make this the primary
            if not user.phone:
                user.phone = new_phone
                user.save(update_fields=['phone'])
            else:
                raise VerificationError("User already has a primary phone and additional phones are not supported")
                
    @classmethod
    def _handle_remove_email(cls, verification):
        """Handle email removal verification"""
        user = verification.user
        email = verification.identifier
        
        if email == user.email:
            # Check if removing primary email is allowed
            if not user.phone:
                raise VerificationError("Cannot remove primary email without a verified phone number")
            user.email = None
            user.save(update_fields=['email'])
        elif hasattr(user, 'additional_emails'):
            user.additional_emails.filter(email=email).delete()
        else:
            raise VerificationError("Email not found")
            
    @classmethod
    def _handle_remove_phone(cls, verification):
        """Handle phone removal verification"""
        user = verification.user
        phone = verification.identifier
        
        if phone == user.phone:
            # Check if removing primary phone is allowed
            if not user.email:
                raise VerificationError("Cannot remove primary phone without a verified email address")
            user.phone = None
            user.save(update_fields=['phone'])
        elif hasattr(user, 'additional_phones'):
            user.additional_phones.filter(phone=phone).delete()
        else:
            raise VerificationError("Phone not found")
            
    @classmethod
    def _handle_password_reset(cls, verification):
        """Handle password reset verification"""
        # Password reset usually requires additional steps in a separate view
        # Just mark that verification is completed
        pass
        
    @classmethod
    def _handle_forgot_password(cls, verification):
        """Handle forgot password verification"""
        # Similar to password reset, actual password change happens in a separate view
        pass 