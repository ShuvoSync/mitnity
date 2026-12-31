# accounts: users, profiles, passwords, event limits

## backend/accounts/backends.py
User = get_user_model()
class EmailOrPhoneBackend(ModelBackend)  # Custom authentication backend that allows login with either email or phone number. Features: - Case-insensitive email...
  def authenticate(request, username=None, password=None, **kwargs)
  def user_can_authenticate(user)  # Override to add additional checks for authentication eligibility.

## backend/accounts/choices.py
class CountryChoices(TextChoices)
  BD = ('BD', 'Bangladesh')
  IN = ('IN', 'India')
  PK = ('PK', 'Pakistan')
  US = ('US', 'United States')
  UK = ('UK', 'United Kingdom')
  CA = ('CA', 'Canada')
class GenderChoices(TextChoices)
  MALE = ('male', 'Male')
  FEMALE = ('female', 'Female')
  OTHER = ('other', 'Other')

## backend/accounts/models.py
def get_default_notification_prefs()
class UserManager(BaseUserManager)
  def find(email=None, phone=None)  # Find a user by email (any letter case) or phone, or return None.
  def create_user(email=None, phone=None, password=None, **extra_fields)  [raises ValueError]
  def create_superuser(email, password=None, **extra_fields)  [raises ValueError]
class User(AbstractBaseUser, PermissionsMixin)
  username = None
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  country = CharField(max_length=2, choices=CountryChoices.choices, default=CountryChoices.BD)
  email = EmailField(unique=True, blank=True, null=True)
  phone = PhoneNumberField(blank=True, null=True, unique=True, region=None)
  is_active = BooleanField(default=True)
  is_staff = BooleanField(default=False)
  is_verified = BooleanField(default=False)
  has_agency = BooleanField(default=False)
  is_pro = BooleanField(default=False)
  is_social_account = BooleanField(default=False)
  has_password = BooleanField(default=True)
  date_joined = DateTimeField(default=timezone.now)
  last_login = DateTimeField(null=True, blank=True)
  objects = UserManager()
  USERNAME_FIELD = 'email'
  indexes = [Index(fields=['email']), Index(fields=['phone']), Index(fields=['country'])]
  def get_username()
  def set_new_password(raw_password)  # Change the password and end every existing login.
  def clean()  [raises ValidationError]
class UserProfile(Model)
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  user = OneToOneField(User, on_delete=CASCADE, related_name='profile')
  first_name = CharField(max_length=30, blank=True)
  last_name = CharField(max_length=30, blank=True)
  bio = TextField(blank=True)
  gender = CharField(max_length=10, choices=GenderChoices.choices, blank=True, null=True, default=None)
  age = PositiveIntegerField(blank=True, null=True, validators=[MinValueValidator(1), MaxValueValidator(120)], defa...
  profile_picture = ImageField(upload_to='profiles/%Y/%m/', blank=True, null=True)
  receive_marketing = BooleanField(default=True)
  notification_prefs = JSONField(default=get_default_notification_prefs, blank=True)
  def _get_full_name()
class EventQuota(Model)
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  user = OneToOneField(User, on_delete=CASCADE, related_name='quota')
  standard_event_limit = PositiveIntegerField(default=3)
  custom_domain_event_limit = PositiveIntegerField(default=0)
  total_standard_created = PositiveIntegerField(default=0)
  total_custom_created = PositiveIntegerField(default=0)
  last_standard_created = DateTimeField(null=True, blank=True)
  last_custom_created = DateTimeField(null=True, blank=True)
  total_event_joined = PositiveIntegerField(default=0)
  def clean()  [raises ValidationError]
  def increment_standard()
  def increment_custom()
  def decrement_standard()
  def decrement_custom()

## backend/accounts/permissions.py
class IsVerifiedUser(BasePermission)
  message = 'Your account must be verified to perform this action.'
  def has_permission(request, view)
class IsProfileOwner(BasePermission)
  message = 'You can only edit your own profile.'
  def has_object_permission(request, view, obj)
class IsAdminOrReadOnly(BasePermission)
  def has_permission(request, view)
class IsOwnerOrReadOnly(BasePermission)
  def has_object_permission(request, view, obj)
class IsNotVerified(BasePermission)
  def has_permission(request, view)

## backend/accounts/serializers/event_quota.py
class EventQuotaSerializer(ModelSerializer)  # Read-only: users must not be able to raise their own limits.
  model = EventQuota
  exclude = ['user']

## backend/accounts/serializers/fields.py
class NormalizedEmailField(EmailField)
  def to_internal_value(data)
class NormalizedPhoneField(CharField)  # Accepts 01712345678 or +8801712345678 and returns +8801712345678.
  def to_internal_value(data)  [raises ValidationError; calls normalize_phone]
class ContactSerializer(Serializer)  # Base for requests that take exactly one of email or phone.
  email = NormalizedEmailField(required=False)
  phone = NormalizedPhoneField(required=False)
  def validate(attrs)  [raises ValidationError]

## backend/accounts/serializers/password.py
class NewPasswordSerializer(Serializer)
  new_password = CharField(trim_whitespace=False, validators=[is_valid_password])
  re_new_password = CharField(trim_whitespace=False)
  def validate(attrs)  [raises ValidationError]
class PasswordChangeSerializer(NewPasswordSerializer)
  old_password = CharField(trim_whitespace=False)
  def validate_old_password(value)  [raises ValidationError]
  def validate(attrs)  [raises ValidationError]
class DeleteAccountSerializer(Serializer)
  password = CharField(trim_whitespace=False)
  def validate_password(value)  [raises ValidationError]
class ForgotPasswordSerializer(ContactSerializer)
class ResetPasswordSerializer(NewPasswordSerializer)
  reset_token = CharField()

## backend/accounts/serializers/profile.py
class UserProfileSerializer(ModelSerializer)
  profile_picture = SafeImageField(required=False, allow_null=True)
  model = UserProfile
  fields = ['first_name', 'last_name', 'bio', 'age', 'gender', 'profile_picture', 'notification_prefs']

## backend/accounts/serializers/user.py
class RegistrationSerializer(ContactSerializer)
  password = CharField(trim_whitespace=False, validators=[is_valid_password])
  re_password = CharField(trim_whitespace=False)
  def validate_email(value)  [raises ValidationError]
  def validate_phone(value)  [raises ValidationError]
  def validate(attrs)  [raises ValidationError]
  def create(validated_data)  [raises ValidationError]
class LoginSerializer(ContactSerializer)
  password = CharField(trim_whitespace=False)
class LogoutSerializer(Serializer)
  refresh = CharField()
class EmailChangeSerializer(Serializer)
  new_email = NormalizedEmailField()
  def validate_new_email(value)  [raises ValidationError]
class PhoneChangeSerializer(Serializer)
  new_phone = NormalizedPhoneField()
  def validate_new_phone(value)  [raises ValidationError]
class UserSerializer(ModelSerializer)
  phone = CharField(read_only=True, allow_null=True)
  profile = UserProfileSerializer(read_only=True)
  full_name = SerializerMethodField()
  model = User
  fields = ['id', 'email', 'phone', 'country', 'is_verified', 'date_joined', 'last_login', 'profile', 'full_name']
  def get_full_name(obj)

## backend/accounts/services.py
# What other apps may ask of accounts. They call these, not the models.
def lock_event_limit(user)  # How many active events this user may have.
def count_new_event(user)  # Statistics only. The limit counts active events.
def uncount_event(user)
def delete_account(user)  # Remove everything personal and close the account for good.

## backend/accounts/tests.py
register verify login; account verify with id in body; register with phone local or international; register rejects bad input; register survives queue outage; unverified login sends new code; login does not reveal accounts; attempt limit blocks even correct code; code expires and works once; resend cooldown then replaces code; hourly limit; password reset; reset hides missing accounts and separates users; change password; email changes only after verification; logout blocks refresh token; quota is read only; delete account; admin and docs pages load

## backend/accounts/urls.py
def verify_urls(prefix, name, purpose)  # The verify and resend URLs that every code flow needs.
  path('register/', RegistrationView.as_view(), name='register')
  path('login/', LoginView.as_view(), name='user-login')
  path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh')
  path('logout/', LogoutView.as_view(), name='user-logout')
  path('user-details/', UserDetailView.as_view(), name='user-detail')
  path('profile/', UserProfileView.as_view(), name='user-profile')
  path('event-quota/', EventQuotaView.as_view(), name='event-quota')
  path('change-password/', ChangePasswordView.as_view(), name='change-password')
  path('account/delete/', DeleteAccountView.as_view(), name='delete-account')
  *verify_urls('auth/account-verify/', 'account', VerificationPurpose.ACCOUNT_VERIFY)
  path('auth/reset-password/', ForgotPasswordView.as_view(), name='request_password_reset')
  *verify_urls('auth/reset-password/verify/', 'password_reset', VerificationPurpose.FORGOT_PASSWORD)
  path('auth/reset-password/confirm/', ResetPasswordView.as_view(), name='confirm_password_reset')
  path('auth/email/change/', ChangeEmailView.as_view(), name='request_email_change')
  *verify_urls('auth/email/change/verify/', 'email_change', VerificationPurpose.EMAIL_CHANGE)
  path('auth/phone/change/', ChangePhoneView.as_view(), name='request_phone_change')
  *verify_urls('auth/phone/change/verify/', 'phone_change', VerificationPurpose.PHONE_CHANGE)

## backend/accounts/utils/constants.py
DEFAULT_NOTIFICATION_PREFS = {'email': {'event_updates': True, 'promotions': True, 'security': True}, 'sms': {'event_reminders': False, ...

## backend/accounts/utils/validators.py
def normalize_phone(phone, country='BD')  # Return the phone in international format, or raise ValueError.  [raises ValueError]
def is_valid_password(password)  # Validate that the password: - Is at least 8 characters long - Contains at least 1 uppercase letter - Contains at leas...  [raises ValidationError]

## backend/accounts/views/delete.py
class DeleteAccountView(GenericAPIView)  # Asks for the password again, because this cannot be undone.
  serializer_class = DeleteAccountSerializer
  permission_classes = [IsAuthenticated]
  throttle_scope = 'auth'
  def post(request)  [calls services.delete_account]

## backend/accounts/views/email_phone.py
class ChangeContactView(GenericAPIView)  # Send a code to the new contact. The change happens once it is confirmed.
  permission_classes = [IsAuthenticated]
  method = None
  def post(request)  [calls sent_response, services.start]
class ChangeEmailView(ChangeContactView)
  serializer_class = EmailChangeSerializer
  method = VerificationMethod.EMAIL
  purpose = VerificationPurpose.EMAIL_CHANGE
  field = 'new_email'
class ChangePhoneView(ChangeContactView)
  serializer_class = PhoneChangeSerializer
  method = VerificationMethod.SMS
  purpose = VerificationPurpose.PHONE_CHANGE
  field = 'new_phone'

## backend/accounts/views/event_quota.py
class EventQuotaView(RetrieveAPIView)
  serializer_class = EventQuotaSerializer
  permission_classes = [IsAuthenticated, IsVerifiedUser]
  def get_object()

## backend/accounts/views/password.py
class ChangePasswordView(GenericAPIView)
  serializer_class = PasswordChangeSerializer
  permission_classes = [IsAuthenticated]
  throttle_scope = 'auth'
  def put(request)
class ForgotPasswordView(GenericAPIView)  # Step 1: send a code. The answer never reveals whether the account exists.
  serializer_class = ForgotPasswordSerializer
  permission_classes = [AllowAny]
  throttle_scope = 'auth'
  def post(request)  [calls services.start, sent_response]
class ResetPasswordView(GenericAPIView)  # Step 3: set the password with the reset_token from the verify step.
  serializer_class = ResetPasswordSerializer
  permission_classes = [AllowAny]
  throttle_scope = 'auth'
  def post(request)  [calls services.reset_password]

## backend/accounts/views/profile.py
class UserProfileView(RetrieveUpdateAPIView)
  serializer_class = UserProfileSerializer
  permission_classes = [IsAuthenticated, IsVerifiedUser]
  def get_object()

## backend/accounts/views/user.py
def start_account_verification(user, request)  [calls services.start]
class RegistrationView(GenericAPIView)
  serializer_class = RegistrationSerializer
  permission_classes = [AllowAny]
  throttle_scope = 'auth'
  def post(request)
class LoginView(GenericAPIView)
  serializer_class = LoginSerializer
  permission_classes = [AllowAny]
  throttle_scope = 'auth'
  def post(request)  [calls tokens_for]
class LogoutView(GenericAPIView)
  serializer_class = LogoutSerializer
  permission_classes = [IsAuthenticated]
  def post(request)
class UserDetailView(RetrieveUpdateAPIView)
  serializer_class = UserSerializer
  permission_classes = [IsAuthenticated]
  def get_object()
