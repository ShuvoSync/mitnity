from rest_framework import generics, permissions

from accounts.models import EventQuota
from accounts.permissions import IsVerifiedUser
from accounts.serializers import EventQuotaSerializer


class EventQuotaView(generics.RetrieveAPIView):
    serializer_class = EventQuotaSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerifiedUser]

    def get_object(self):
        return EventQuota.objects.get_or_create(user=self.request.user)[0]
