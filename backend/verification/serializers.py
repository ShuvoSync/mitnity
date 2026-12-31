from rest_framework import serializers

from verification.models import Verification


class VerificationSerializer(serializers.ModelSerializer):
    is_verified = serializers.BooleanField(read_only=True)

    class Meta:
        model = Verification
        fields = [
            "id",
            "verification_method",
            "purpose",
            "status",
            "is_verified",
            "created_at",
            "expires_at",
            "verified_at",
        ]
        read_only_fields = fields


class CodeSerializer(serializers.Serializer):
    code = serializers.RegexField(
        r"^[0-9]{6}$", error_messages={"invalid": "Code must be 6 digits."}
    )


class VerificationIdSerializer(serializers.Serializer):
    verification_id = serializers.UUIDField()


class VerificationCodeSerializer(VerificationIdSerializer, CodeSerializer):
    pass


class EmptySerializer(serializers.Serializer):
    pass
