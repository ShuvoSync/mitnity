from rest_framework import serializers
from accounts.models import User, UserProfile, EventQuota
from accounts.utils.validators import is_valid_password
from communication.notifier import send_verification
from rest_framework.exceptions import ValidationError
from dj_rest_auth.serializers import LoginSerializer
import logging
from django.db import transaction
from django.utils.translation import gettext_lazy as _
from verification.models import Verification
from verification.choices import VerificationMethod, VerificationPurpose
from verification.exceptions import VerificationError
from verification.utils.verification_manager import VerificationManager

logger = logging.getLogger(__name__)


class RegistrationSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False)
    phone = serializers.CharField(required=False)
    password = serializers.CharField(
        write_only=True, 
        min_length=8, 
        validators=[is_valid_password],
        style={'input_type': 'password'}  # For better API documentation
    )
    re_password = serializers.CharField(
        write_only=True, 
        min_length=8,
        style={'input_type': 'password'}
    )

    def validate(self, data):
        email = data.get("email")
        phone = data.get("phone")

        if not email and not phone:
            raise serializers.ValidationError(_("Either email or phone is required."))
        if email and phone:
            raise serializers.ValidationError(_("Only one of email or phone should be provided."))
        
        # Check existing users
        if email and User.objects.filter(email=email).exists():
            raise serializers.ValidationError(_("Email already exists."))
        if phone and User.objects.filter(phone=phone).exists():
            raise serializers.ValidationError(_("Phone already exists."))
        
        # Password validation
        if data["password"] != data["re_password"]:
            raise serializers.ValidationError(_("Passwords do not match."))
            
        return data

    def handle_verification(self, user, request=None):
        """Create and send verification for new user"""
        try:
            # Get the identifier from validated data
            email = self.validated_data.get('email')
            phone = self.validated_data.get('phone')
            
            # Determine verification method and identifier
            if email:
                method = VerificationMethod.EMAIL
                identifier = email
            else:
                method = VerificationMethod.SMS
                identifier = phone
            
            # Create verification
            verification = VerificationManager.create_verification(
                user=user,  # Can be None for non-authenticated flows
                method=method,
                purpose=VerificationPurpose.ACCOUNT_VERIFY,
                identifier=identifier,
                request=request
            )
             
            return verification
                
        except VerificationError as e:
            logger.error(f"Failed to create verification: {str(e)}")
            raise serializers.ValidationError(str(e))
        except Exception as e:
            logger.error(f"Failed to create verification: {str(e)}")
            raise serializers.ValidationError(_("Failed to create verification. Please try again."))
            
    def create(self, validated_data):
        try:
            with transaction.atomic():
                # Create user
                user = User.objects.create_user(
                    email=validated_data.get("email"),
                    phone=validated_data.get("phone"),
                    is_verified=False
                )
                user.set_password(validated_data["password"])
                user.save()
                
                # Create related models
                UserProfile.objects.create(user=user)
                EventQuota.objects.create(user=user)
                
                # Handle verification
                request = self.context.get('request')
                verification = self.handle_verification(user, request)
                
                # Return both user and verification
                return {
                    'user': user,
                    'verification': verification
                }

        except serializers.ValidationError:
            # Re-raise validation errors
            raise
        except Exception as e:
            logger.error(f"User registration failed: {str(e)}")
            raise serializers.ValidationError(_("Registration failed. Please try again."))

class LoginSerializer(LoginSerializer):
    username = None
    email = serializers.EmailField(required=False)
    phone = serializers.CharField(required=False)
    password = serializers.CharField(
        write_only=True, 
        style={'input_type': 'password'},
        trim_whitespace=False
    )

    def validate(self, attrs):
        email = attrs.get('email')
        phone = attrs.get('phone')
        password = attrs.get('password')

        if not (email or phone):
            raise serializers.ValidationError("Either email or phone is required.")

        # Find user
        user = None
        if email:
            user = User.objects.filter(email=email).first()
        elif phone:
            user = User.objects.filter(phone=phone).first()

        if not user:
            raise serializers.ValidationError("No account found with these credentials.")

        if not user.check_password(password):
            raise serializers.ValidationError("Invalid password.")

        if not user.is_active:
            raise serializers.ValidationError("Account is disabled.")

        if not user.is_verified:
            raise serializers.ValidationError(
                "Account not verified. Please verify your account.",
                code='unverified'
            )

        # This is important for JWT/dj-rest-auth to work properly
        attrs['user'] = user
        return attrs


class UserSerializer(serializers.ModelSerializer):
    profile = serializers.SerializerMethodField(read_only=True)
    full_name = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "phone",
            "country",
            "is_verified",
            "date_joined",
            "last_login",
            "profile",
            "full_name"
        ]
        read_only_fields = ['is_verified', 'date_joined', 'last_login']

    def get_profile(self, obj):
        if not hasattr(obj, 'profile'):
            return None
            
        profile = obj.profile
        return {
            "first_name": profile.first_name,
            "last_name": profile.last_name,
            "bio": profile.bio,
            "age": profile.age,
            "gender": profile.gender,
            "profile_picture": profile.profile_picture.url if profile.profile_picture else None,
            "notification_prefs": profile.notification_prefs,
        }

    def get_full_name(self, obj):
        if hasattr(obj, 'profile'):
            return obj.profile._get_full_name()
        return None


class LogoutSerializer(serializers.Serializer):
    refresh_token = serializers.CharField(required=False)
    
    def validate(self, attrs):
        if not self.context["request"].user.is_authenticated:
            raise ValidationError("User is not authenticated.")
        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        user = request.user
        
        # If using JWT
        if hasattr(request, 'refresh_token'):
            request.refresh_token.blacklist()
            
        # If using Token authentication
        if hasattr(user, 'auth_token'):
            user.auth_token.delete()
            
        return {"detail": "Successfully logged out."}