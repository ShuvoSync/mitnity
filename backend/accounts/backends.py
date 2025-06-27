from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q
from django.core.exceptions import MultipleObjectsReturned

User = get_user_model()

class EmailOrPhoneBackend(ModelBackend):
    """
    Custom authentication backend that allows login with either email or phone number.
    
    Features:
    - Case-insensitive email matching
    - Single query for both email and phone lookup
    - Proper handling of multiple user matches
    - Support for Django's permission system
    - Improved error handling
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        # Get the identifier from either username or kwargs
        identifier = username or kwargs.get('email') or kwargs.get('phone')
        if not identifier or not password:
            return None

        try:
            # Case-insensitive email matching, exact phone matching
            user = User.objects.get(
                Q(email__iexact=identifier) | 
                Q(phone=identifier)
            )
        except User.DoesNotExist:
            # Run the default password hasher once to reduce timing difference
            User().set_password(password)
            return None
        except MultipleObjectsReturned:
            # Handle rare case where email/phone might not be unique
            return None

        # Verify password and check if user can authenticate
        if user.check_password(password) and self.user_can_authenticate(user):
            return user

        return None

    def user_can_authenticate(self, user):
        """
        Override to add additional checks for authentication eligibility.
        """
        is_active = super().user_can_authenticate(user)
        # Add any additional checks here (e.g., is_verified)
        return is_active and (user.is_verified if hasattr(user, 'is_verified') else True)