from rest_framework import generics, permissions
from accounts.models import UserProfile
from accounts.serializers import (
    UserProfileSerializer,
)
from accounts.permissions import IsVerifiedUser


class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    queryset = UserProfile.objects.all()
    permission_classes = [permissions.IsAuthenticated, IsVerifiedUser]

    def get_object(self):
        return self.request.user.profile
