from django.urls import path
from .views import (
    VerifyCodeView,
    ResendVerificationView,
    VerificationStatusView,
    ChangeMethodView,
)

app_name = 'verification'

urlpatterns = [
    # Main verification endpoints
    path('verify/<uuid:verification_id>/', VerifyCodeView.as_view(), name='verify_code'),
    path('verify/<uuid:verification_id>/resend/', ResendVerificationView.as_view(), name='resend_verification'),
    path('verify/<uuid:verification_id>/status/', VerificationStatusView.as_view(), name='verification_status'),
    path('verify/<uuid:verification_id>/change-method/', ChangeMethodView.as_view(), name='change_method'),
]
