from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from accounts.serializers import EmailChangeSerializer, PhoneChangeSerializer
from verification import services
from verification.choices import VerificationMethod, VerificationPurpose
from verification.views import sent_response


class ChangeContactView(generics.GenericAPIView):
    """Send a code to the new contact. The change happens once it is confirmed."""

    permission_classes = [IsAuthenticated]
    method = purpose = field = None

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return sent_response(
            *services.start(
                user=request.user,
                method=self.method,
                purpose=self.purpose,
                identifier=serializer.validated_data[self.field],
                request=request,
            )
        )


class ChangeEmailView(ChangeContactView):
    serializer_class = EmailChangeSerializer
    method = VerificationMethod.EMAIL
    purpose = VerificationPurpose.EMAIL_CHANGE
    field = "new_email"


class ChangePhoneView(ChangeContactView):
    serializer_class = PhoneChangeSerializer
    method = VerificationMethod.SMS
    purpose = VerificationPurpose.PHONE_CHANGE
    field = "new_phone"
