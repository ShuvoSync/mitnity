from dj_rest_auth.registration.views import SocialLoginView
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.facebook.views import FacebookOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from django.conf import settings


# Social authentication views
class GoogleLogin(SocialLoginView):
    try:
        adapter_class = GoogleOAuth2Adapter
        # callback_url = settings.GOOGLE_CALLBACK_URL
        client_class = OAuth2Client
    except Exception as e:
        print(e)


class FacebookLogin(SocialLoginView):
    try:
        adapter_class = FacebookOAuth2Adapter
        # callback_url = settings.FB_CALLBACK_URL
        client_class = OAuth2Client
    except Exception as e:
        print(e)
