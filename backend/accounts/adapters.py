from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.conf import settings
from django.contrib.auth import get_user_model

User = get_user_model()


class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    def pre_social_login(self, request, sociallogin):
        # Auto-connect social account to existing user
        user = sociallogin.user
        if user.id:
            return
        try:
            email = user.email
            if email:
                existing = User.objects.get(email=email)
                sociallogin.connect(request, existing)
        except User.DoesNotExist:
            pass

    def populate_user(self, request, sociallogin, data):
        user = super().populate_user(request, sociallogin, data)
        # Set country based on social profile
        if "locale" in data:
            if data["locale"] == "bn_BD":
                user.country = "BD"
            elif data["locale"] == "hi_IN":
                user.country = "IN"
            elif data["locale"] == "ur_PK":
                user.country = "PK"
        return user
