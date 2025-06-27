from rest_framework import serializers
from django.utils.translation import gettext_lazy as _
from accounts.models import User
from verification.models import Verification
from verification.choices import VerificationPurpose, VerificationMethod
import logging

logger = logging.getLogger(__name__)


class EmailChangeSerializer(serializers.Serializer):
    verification_id = serializers.UUIDField(required=True)

    def validate(self, attrs):
        try:
            verification = Verification.objects.get(
                id=attrs["verification_id"],
                purpose__in=[
                    VerificationPurpose.EMAIL_CHANGE,
                    VerificationPurpose.ADD_EMAIL,
                ],
                is_verified=True,
            )
            if not verification.identifier:
                raise serializers.ValidationError(
                    _("No new email associated with this verification")
                )
        except Verification.DoesNotExist:
            raise serializers.ValidationError(_("Invalid or expired verification"))

        attrs["verification"] = verification
        return attrs

    def save(self):
        verification = self.validated_data["verification"]
        user = verification.user
        user.email = verification.identifier
        user.save(update_fields=['email'])
        return user


class PhoneChangeSerializer(serializers.Serializer):
    verification_id = serializers.UUIDField(required=True)

    def validate(self, attrs):
        try:
            verification = Verification.objects.get(
                id=attrs["verification_id"],
                purpose__in=[
                    VerificationPurpose.PHONE_CHANGE,
                    VerificationPurpose.ADD_PHONE,
                ],
                is_verified=True,
            )
            if not verification.identifier:
                raise serializers.ValidationError(
                    _("No new phone number associated with this verification")
                )
        except Verification.DoesNotExist:
            raise serializers.ValidationError(_("Invalid or expired verification"))

        attrs["verification"] = verification
        return attrs

    def save(self):
        verification = self.validated_data["verification"]
        user = verification.user
        user.phone = verification.identifier
        user.save(update_fields=['phone'])
        return user
