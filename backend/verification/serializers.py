from rest_framework import serializers
from django.utils.translation import gettext_lazy as _
from verification.models import Verification
from verification.choices import VerificationStatus, VerificationPurpose, VerificationMethod
from verification.utils.verification_manager import VerificationManager
import logging
from django.contrib.auth import get_user_model

logger = logging.getLogger(__name__)
User = get_user_model()

class VerificationSerializer(serializers.ModelSerializer):
    """Serializer for verification model"""
    class Meta:
        model = Verification
        fields = [
            'id',
            'verification_method',
            'purpose',
            'status',
            'is_verified',
            'created_at',
            'expires_at',
            'verified_at'
        ]
        read_only_fields = fields

class VerifyCodeSerializer(serializers.Serializer):
    """Serializer for verifying codes"""
    code = serializers.CharField(required=True)

    def validate_code(self, value):
        """Validate code format"""
        if not value.isdigit() or len(value) != 6:
            raise serializers.ValidationError(_('Code must be 6 digits.'))
        return value

class ChangeMethodSerializer(serializers.Serializer):
    """
    Serializer for changing verification method.
    Used when user wants to switch between email/SMS verification.
    """
    method = serializers.ChoiceField(choices=VerificationMethod.choices, required=True)
    contact = serializers.CharField(required=True, help_text=_('Email or phone number for the new method'))

    def validate(self, attrs):
        """Validate method change request"""
        verification = self.context.get('verification')
        method = attrs['method']
        contact = attrs['contact']
        user = self.context['request'].user

        if not verification:
            raise serializers.ValidationError(_('Verification not found.'))

        if verification.is_verified:
            raise serializers.ValidationError(_('This verification is already completed.'))

        if verification.status == VerificationStatus.CANCELLED:
            raise serializers.ValidationError(_('This verification has been cancelled.'))

        # Account verification: No method change allowed
        if verification.purpose == VerificationPurpose.ACCOUNT_VERIFY:
            raise serializers.ValidationError(
                _('Cannot change verification method during account verification. Please verify the contact provided during registration.')
            )

        # Password Reset: Allow any method but validate contact ownership
        elif verification.purpose == VerificationPurpose.PASSWORD_RESET:
            # Validate contact format
            if method == VerificationMethod.EMAIL:
                email_serializer = serializers.EmailField()
                try:
                    email_serializer.run_validation(contact)
                except serializers.ValidationError:
                    raise serializers.ValidationError(_('Invalid email address.'))
                
                # Check if email exists in any user's profile
                if not User.objects.filter(email=contact).exists():
                    raise serializers.ValidationError(_('No account found with this email address.'))
                
            elif method == VerificationMethod.SMS:
                # Add your phone number validation logic here
                if not contact.replace('+', '').isdigit():
                    raise serializers.ValidationError(_('Invalid phone number.'))
                
                # Check if phone exists in any user's profile
                if not User.objects.filter(phone=contact).exists():
                    raise serializers.ValidationError(_('No account found with this phone number.'))

        # Email/Phone Change: Only allow new, unused contacts
        else:
            # Validate contact format
            if method == VerificationMethod.EMAIL:
                email_serializer = serializers.EmailField()
                try:
                    email_serializer.run_validation(contact)
                except serializers.ValidationError:
                    raise serializers.ValidationError(_('Invalid email address.'))
                
                # Check if email is already in use
                if User.objects.filter(email=contact).exists():
                    raise serializers.ValidationError(_('This email address is already in use.'))
                
            elif method == VerificationMethod.SMS:
                # Add your phone number validation logic here
                if not contact.replace('+', '').isdigit():
                    raise serializers.ValidationError(_('Invalid phone number.'))
                
                # Check if phone is already in use
                if User.objects.filter(phone=contact).exists():
                    raise serializers.ValidationError(_('This phone number is already in use.'))

            # Don't allow using current contact methods
            if user.is_authenticated:
                if method == VerificationMethod.EMAIL and contact == user.email:
                    raise serializers.ValidationError(_('Cannot use your current email address.'))
                if method == VerificationMethod.SMS and contact == user.phone:
                    raise serializers.ValidationError(_('Cannot use your current phone number.'))

        return attrs

class ResendVerificationSerializer(serializers.Serializer):
    """
    Serializer for resending verification codes.
    No fields needed - just validates the verification state.
    """
    def validate(self, attrs):
        """Validate the resend request"""
        verification = self.context.get('verification')
        
        if not verification:
            raise serializers.ValidationError(_('Verification not found.'))
            
        if verification.is_verified:
            raise serializers.ValidationError(_('This verification is already completed.'))
            
        if verification.status == VerificationStatus.CANCELLED:
            raise serializers.ValidationError(_('This verification has been cancelled.'))

        # Check if we can resend
        if not verification.has_attempts_left:
            raise serializers.ValidationError(_("Maximum verification attempts reached. Please create a new verification."))

        # Allow resend if:
        # 1. Code is expired, OR
        # 2. All attempts are used but still within expiry window
        # if not verification.is_expired and verification.total_attempts == 0:
        #     raise serializers.ValidationError(_("Please wait for the current code to expire or use the existing code."))
        
        return attrs
