from django.urls import path
from .views import (
    LoginView,
    UserDetailView,
    UserProfileView,
    RegistrationView,
    LogoutView,
    # GoogleLogin,
    # FacebookLogin,
    ChangePasswordView,
    ForgotPasswordView,
    ResetPasswordView,
    EventQuotaView,
)
from .views.password import (
    RequestPasswordResetView,
    VerifyPasswordResetView,
    ResendPasswordResetView
)
from .views.email_phone import (
    VerifyEmailView,
    ResendEmailVerificationView,
    ChangeEmailView
)

app_name = 'accounts'

urlpatterns = [
    path("register/", RegistrationView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="user-login"),
    path("logout/", LogoutView.as_view(), name="user-logout"),
    path("user-details/", UserDetailView.as_view(), name="user-detail"),
    path("profile/", UserProfileView.as_view(), name="user-profile"),
    # path("auth/google/", GoogleLogin.as_view(), name="google_login"),
    # path("auth/facebook/", FacebookLogin.as_view(), name="fb_login"),
    path("change-password/", ChangePasswordView.as_view(), name="change-password"),
    path("forgot-password/", ForgotPasswordView.as_view(), name="forgot-password"),
    path("reset-password/", ResetPasswordView.as_view(), name="reset-password"),
    path("event-quota/", EventQuotaView.as_view(), name="event-quota"),
    # Account verification flow
    path('auth/account-verify/', VerifyEmailView.as_view(), name='verify_account'),
    path('auth/account-verify/resend/', ResendEmailVerificationView.as_view(), name='resend_account_verification'),
    
    # Password reset flow
    path('auth/reset-password/', RequestPasswordResetView.as_view(), name='request_password_reset'),
    path('auth/reset-password/verify/', VerifyPasswordResetView.as_view(), name='verify_password_reset'),
    path('auth/reset-password/verify/resend/', ResendPasswordResetView.as_view(), name='resend_password_reset'),
    
    # Email change flow (for logged-in users)
    path('auth/email/change/', ChangeEmailView.as_view(), name='request_email_change'),
    path('auth/email/change/verify/', VerifyEmailView.as_view(), name='verify_email_change'),
    path('auth/email/change/verify/resend/', ResendEmailVerificationView.as_view(), name='resend_email_change'),
]
