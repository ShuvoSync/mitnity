from rest_framework.permissions import BasePermission


class IsVerifiedUser(BasePermission):
    message = "Your account must be verified to perform this action."

    def has_permission(self, request, view):
        return request.user.is_verified


class IsProfileOwner(BasePermission):
    message = "You can only edit your own profile."

    def has_object_permission(self, request, view, obj):
        return obj.user == request.user


class IsAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in ("GET", "HEAD", "OPTIONS") or request.user.is_staff


class IsOwnerOrReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        return obj.user == request.user


class IsNotVerified(BasePermission):
    def has_permission(self, request, view):
        return not request.user.is_verified
