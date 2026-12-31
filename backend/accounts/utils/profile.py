from rest_framework import generics, permissions

from accounts.models import UserProfile
from accounts.permissions import IsVerifiedUser
from accounts.serializers import UserProfileSerializer


class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerifiedUser]

    def get_object(self):
        return UserProfile.objects.get_or_create(user=self.request.user)[0]
