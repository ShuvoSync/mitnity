from rest_framework import serializers
from accounts.models import User
from accounts.utils.validators import is_valid_password, is_valid_phone_number
from communication.notifier import send_verification
from rest_framework.exceptions import ValidationError
import logging

logger = logging.getLogger(__name__)


class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True, required=True, min_length=8)
    new_password = serializers.CharField(
        write_only=True,
        required=True,
        min_length=8,
        validators=[is_valid_password],
    )
    re_new_password = serializers.CharField(
        write_only=True, required=True, min_length=8
    )

    def validate(self, data):
        user = self.context["request"].user
        if not user.check_password(data["old_password"]):
            raise ValidationError("Old password is incorrect.")
        if data["old_password"] == data["new_password"]:
            raise ValidationError("New password must be different from old password.")
        if data["new_password"] != data["re_new_password"]:
            raise ValidationError("New passwords do not match.")
        return data

    def save(self):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save()
        return user


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False)
    phone = serializers.CharField(required=False)

    def validate_email(self, value):
        if not User.objects.filter(email=value).exists():
            raise ValidationError("User with this email does not exist.")
        return value

    def validate_phone(self, value):
        valid, reason = is_valid_phone_number(value)
        if not valid:
            raise ValidationError(reason)
        if not User.objects.filter(phone=value).exists():
            raise ValidationError("User with this phone does not exist.")
        return value

    def validate(self, attrs):
        if not attrs.get("email") and not attrs.get("phone"):
            raise ValidationError("Either email or phone is required.")
        if attrs.get("email") and attrs.get("phone"):
            raise ValidationError("Only one of email or phone should be provided.")
        return attrs

    def save(self):
        user = User.objects.get(email=self.validated_data["email"])
        send_verification(
            user=user, verification_method="email", purpose="password_reset"
        )
        return user


class ResetPasswordSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=6, min_length=6, required=True)
    new_password = serializers.CharField(
        write_only=True, min_length=8, validators=[is_valid_password]
    )
    re_new_password = serializers.CharField(write_only=True, min_length=8)

    def validate(self, data):
        user = self.context["request"].user
        if not user.is_authenticated:
            raise ValidationError("User must be authenticated to reset password.")
        if not data.get("code"):
            raise ValidationError("Verification code is required.")
        if data["new_password"] != data["re_new_password"]:
            raise ValidationError("New passwords do not match.")
        # Here you would typically verify the code against a verification service
        return data

    def save(self):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save()
        return user


# # serializers.py
# class PasswordResetSerializer(serializers.Serializer):
#     verification_id = serializers.UUIDField()
#     new_password = serializers.CharField()

#     def validate(self, data):
#         try:
#             self.verification = Verification.objects.get(
#                 id=data['verification_id'],
#                 purpose=VerificationPurpose.PASSWORD_RESET,
#                 is_verified=True
#             )
#         except Verification.DoesNotExist:
#             raise serializers.ValidationError("Invalid verification")
#         return data

#     def save(self):
#         user = self.verification.user
#         user.set_password(self.validated_data['new_password'])
#         user.save()
#         return user
