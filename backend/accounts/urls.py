from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from verification.choices import VerificationPurpose
from verification.views import ConfirmByBodyView, ResendByBodyView
from .views import (
    ChangeEmailView,
    ChangePasswordView,
    ChangePhoneView,
    DeleteAccountView,
    EventQuotaView,
    ForgotPasswordView,
    LoginView,
    LogoutView,
    RegistrationView,
    ResetPasswordView,
    UserDetailView,
    UserProfileView,
)
app_name = "accounts"


def verify_urls(prefix, name, purpose):
    """The verify and resend URLs that every code flow needs."""
    options = {"purposes": [purpose]}
    return [
        path(prefix, ConfirmByBodyView.as_view(**options), name=f"verify_{name}"),
        path(f"{prefix}resend/", ResendByBodyView.as_view(**options), name=f"resend_{name}"),
    ]


urlpatterns = [
    path("register/", RegistrationView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="user-login"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("logout/", LogoutView.as_view(), name="user-logout"),
    path("user-details/", UserDetailView.as_view(), name="user-detail"),
    path("profile/", UserProfileView.as_view(), name="user-profile"),
    path("event-quota/", EventQuotaView.as_view(), name="event-quota"),
    path("change-password/", ChangePasswordView.as_view(), name="change-password"),
    path("account/delete/", DeleteAccountView.as_view(), name="delete-account"),
    # Account verification
    *verify_urls("auth/account-verify/", "account", VerificationPurpose.ACCOUNT_VERIFY),
    # Password reset: request, verify the code, then confirm with reset_token
    path("auth/reset-password/", ForgotPasswordView.as_view(), name="request_password_reset"),
    *verify_urls("auth/reset-password/verify/", "password_reset", VerificationPurpose.FORGOT_PASSWORD),
    path("auth/reset-password/confirm/", ResetPasswordView.as_view(), name="confirm_password_reset"),
    # Email and phone change
    path("auth/email/change/", ChangeEmailView.as_view(), name="request_email_change"),
    *verify_urls("auth/email/change/verify/", "email_change", VerificationPurpose.EMAIL_CHANGE),
    path("auth/phone/change/", ChangePhoneView.as_view(), name="request_phone_change"),
    *verify_urls("auth/phone/change/verify/", "phone_change", VerificationPurpose.PHONE_CHANGE),
]
