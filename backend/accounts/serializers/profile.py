from rest_framework import serializers
from accounts.models import UserProfile
from accounts.utils.constants import DEFAULT_NOTIFICATION_PREFS
from core.uploads import SafeImageField


class UserProfileSerializer(serializers.ModelSerializer):
    profile_picture = SafeImageField(required=False, allow_null=True)

    def validate_notification_prefs(self, value):
        """Only the switches that exist, so nobody can store other things here."""
        saved = getattr(self.instance, "notification_prefs", None) or {}
        result = {}
        for channel, switches in DEFAULT_NOTIFICATION_PREFS.items():
            sent = value.get(channel, {}) if isinstance(value, dict) else None
            if not isinstance(sent, dict):
                raise serializers.ValidationError("Send an object with email, sms and push.")
            old = {**switches, **saved.get(channel, {})}
            result[channel] = {
                name: sent[name] if isinstance(sent.get(name), bool) else old[name]
                for name in switches
            }
        return result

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
