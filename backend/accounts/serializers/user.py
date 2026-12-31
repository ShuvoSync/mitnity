from django.db import IntegrityError, transaction
from rest_framework import serializers

from accounts.models import EventQuota, User, UserProfile
from accounts.serializers.fields import (
    ContactSerializer,
    NormalizedEmailField,
    NormalizedPhoneField,
)
from accounts.serializers.profile import UserProfileSerializer
from accounts.utils.validators import is_valid_password


class RegistrationSerializer(ContactSerializer):
    password = serializers.CharField(
        write_only=True, trim_whitespace=False, validators=[is_valid_password]
    )
    re_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Email already exists.")
        return value

    def validate_phone(self, value):
        if User.objects.filter(phone=value).exists():
            raise serializers.ValidationError("Phone already exists.")
        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if attrs["password"] != attrs["re_password"]:
            raise serializers.ValidationError("Passwords do not match.")
        return attrs

    def create(self, validated_data):
        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    email=validated_data.get("email"),
                    phone=validated_data.get("phone"),
                    password=validated_data["password"],
                )
                UserProfile.objects.create(user=user)
                EventQuota.objects.create(user=user)
        except IntegrityError:
            # Two sign-ups for the same contact at the same moment.
            raise serializers.ValidationError("This account already exists.")
        return user


class LoginSerializer(ContactSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(write_only=True)


class EmailChangeSerializer(serializers.Serializer):
    new_email = NormalizedEmailField()

    def validate_new_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("This email is already in use.")
        return value


class PhoneChangeSerializer(serializers.Serializer):
    new_phone = NormalizedPhoneField()

    def validate_new_phone(self, value):
        if User.objects.filter(phone=value).exists():
            raise serializers.ValidationError("This phone is already in use.")
        return value


class UserSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(read_only=True, allow_null=True)
    profile = UserProfileSerializer(read_only=True)
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "phone",
            "country",
            "is_verified",
            "date_joined",
            "last_login",
            "profile",
            "full_name",
        ]
        # Email and phone change only through their verified flows.
        read_only_fields = ["email", "is_verified", "date_joined", "last_login"]

    def get_full_name(self, obj) -> str | None:
        profile = getattr(obj, "profile", None)
        return profile._get_full_name() if profile else None
