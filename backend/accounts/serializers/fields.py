from rest_framework import serializers

from accounts.utils.validators import normalize_phone


class NormalizedEmailField(serializers.EmailField):
    def to_internal_value(self, data):
        return super().to_internal_value(data).lower()


class NormalizedPhoneField(serializers.CharField):
    """Accepts 01712345678 or +8801712345678 and returns +8801712345678."""

    def to_internal_value(self, data):
        try:
            return normalize_phone(super().to_internal_value(data))
        except ValueError as error:
            raise serializers.ValidationError(str(error))


class ContactSerializer(serializers.Serializer):
    """Base for requests that take exactly one of email or phone."""

    email = NormalizedEmailField(required=False)
    phone = NormalizedPhoneField(required=False)

    def validate(self, attrs):
        if bool(attrs.get("email")) == bool(attrs.get("phone")):
            raise serializers.ValidationError("Provide either an email or a phone.")
        return attrs
