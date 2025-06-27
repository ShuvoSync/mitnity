from rest_framework import serializers
from accounts.models import UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = [
            "first_name",
            "last_name",
            "bio",
            "age",
            "gender",
            "profile_picture",
            "notification_prefs",
        ]
        extra_kwargs = {"profile_picture": {"required": False}}
