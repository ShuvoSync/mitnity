from rest_framework import status
from rest_framework.exceptions import APIException


class PaymentUnavailableError(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Payment is not available right now. Please try again shortly."
    default_code = "payment_unavailable"


class InvalidWebhookError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Invalid signature."
    default_code = "invalid_webhook"
