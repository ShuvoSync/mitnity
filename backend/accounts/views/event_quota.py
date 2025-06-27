from rest_framework import generics, status, permissions
from accounts.models import User, EventQuota
from accounts.serializers.event_quota import EventQuotaSerializer


from accounts.permissions import IsNotVerified, IsVerifiedUser


class EventQuotaView(generics.RetrieveUpdateAPIView):
    serializer_class = EventQuotaSerializer
    queryset = EventQuota.objects.all()
    permission_classes = [permissions.IsAuthenticated, IsVerifiedUser]

    def get_object(self):
        return self.request.user.event_quota
