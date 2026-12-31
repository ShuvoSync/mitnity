from django.urls import path

from .views import ResendVerificationView, VerificationStatusView, VerifyCodeView

app_name = "verification"
urlpatterns = [
    path("verify/<uuid:verification_id>/", VerifyCodeView.as_view(), name="verify_code"),
    path("verify/<uuid:verification_id>/resend/", ResendVerificationView.as_view(), name="resend_verification"),
    path("verify/<uuid:verification_id>/status/", VerificationStatusView.as_view(), name="verification_status"),
]
