from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts import services
from accounts.serializers.password import DeleteAccountSerializer


class DeleteAccountView(generics.GenericAPIView):
    """Asks for the password again, because this cannot be undone."""

    serializer_class = DeleteAccountSerializer
    permission_classes = [IsAuthenticated]
    throttle_scope = "auth"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.delete_account(request.user)
        return Response({"message": "Your account is deleted."})
