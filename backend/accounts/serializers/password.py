from rest_framework import serializers
from accounts.serializers.fields import ContactSerializer
from accounts.utils.validators import is_valid_password


class NewPasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(
        write_only=True, trim_whitespace=False, validators=[is_valid_password]
    )
    re_new_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["re_new_password"]:
            raise serializers.ValidationError("New passwords do not match.")
        return attrs


class PasswordChangeSerializer(NewPasswordSerializer):
    old_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_old_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Old password is incorrect.")
        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if attrs["old_password"] == attrs["new_password"]:
            raise serializers.ValidationError(
                "New password must be different from old password."
            )
        return attrs


class DeleteAccountSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("The password is incorrect.")
        return value


class ForgotPasswordSerializer(ContactSerializer):
    pass


class ResetPasswordSerializer(NewPasswordSerializer):
    reset_token = serializers.CharField(write_only=True)
