from rest_framework import serializers
from accounts.models import UserProfile
from core.uploads import SafeImageField
class UserProfileSerializer(serializers.ModelSerializer):
    profile_picture = SafeImageField(required=False, allow_null=True)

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
