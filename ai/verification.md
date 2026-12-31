# verification: codes sent by email and SMS

## backend/verification/choices.py
class VerificationMethod(TextChoices)
  EMAIL = ('email', 'Email')
  SMS = ('sms', 'SMS')
class VerificationPurpose(TextChoices)
  ACCOUNT_VERIFY = ('account_verify', 'Account Verification')
  FORGOT_PASSWORD = ('forgot_password', 'Password Reset')
  EMAIL_CHANGE = ('email_change', 'Email Change')
  PHONE_CHANGE = ('phone_change', 'Phone Change')
class VerificationStatus(TextChoices)
  PENDING = ('pending', 'Pending')
  SUCCESS = ('success', 'Success')
  CANCELLED = ('cancelled', 'Cancelled')

## backend/verification/exceptions.py
class VerificationError(APIException)  # DRF turns this into a JSON response, so views do not need try/except.
  status_code = HTTP_400_BAD_REQUEST
  default_code = 'verification_error'
class InvalidCodeError(VerificationError)
  default_code = 'invalid_code'
class TooManyAttemptsError(VerificationError)
  default_code = 'too_many_attempts'
class RateLimitError(VerificationError)
  status_code = HTTP_429_TOO_MANY_REQUESTS
  default_code = 'rate_limited'

## backend/verification/models.py
class Verification(Model)  # One request to prove control of an email address or phone number. All rules live in verification.services; only a has...
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  user = ForeignKey(settings.AUTH_USER_MODEL, on_delete=CASCADE, related_name='verifications', null=True, blank=True)
  verification_method = CharField(max_length=10, choices=VerificationMethod.choices)
  purpose = CharField(max_length=20, choices=VerificationPurpose.choices)
  identifier = CharField(max_length=255)
  status = CharField(max_length=10, choices=VerificationStatus.choices, default=VerificationStatus.PENDING)
  code_hash = CharField(max_length=64)
  attempts = PositiveSmallIntegerField(default=0)
  send_count = PositiveSmallIntegerField(default=1)
  last_sent_at = DateTimeField(default=timezone.now)
  created_at = DateTimeField(auto_now_add=True)
  expires_at = DateTimeField()
  verified_at = DateTimeField(null=True, blank=True)
  consumed_at = DateTimeField(null=True, blank=True)
  ip_address = GenericIPAddressField(null=True, blank=True)
  user_agent = TextField(blank=True)
  indexes = [Index(fields=['identifier', 'purpose', 'created_at'])]
  def is_verified()
  def is_expired()

## backend/verification/serializers.py
class VerificationSerializer(ModelSerializer)
  is_verified = BooleanField(read_only=True)
  model = Verification
  fields = ['id', 'verification_method', 'purpose', 'status', 'is_verified', 'created_at', 'expires_at', 'verified_at']
class CodeSerializer(Serializer)
  code = RegexField('^[0-9]{6}$')
class VerificationIdSerializer(Serializer)
  verification_id = UUIDField()
class VerificationCodeSerializer(VerificationIdSerializer, CodeSerializer)
class EmptySerializer(Serializer)

## backend/verification/services.py
# The only place that creates, sends and checks verification codes. start() create a verification and send its code res...
RESET_SALT = 'mitnity.password-reset'
def _setting(name)
def _hash(verification_id, code)
def _set_new_code(verification)
def _deliver(verification, code)  # Queue the message. Returns False if the queue is unreachable.  [calls queue_task]
def start(*, user, method, purpose, identifier, request=None)  # Returns (verification, code_sent).  [raises RateLimitError]
def _get_locked(verification_id, purposes, actor)  [raises InvalidCodeError]
def resend(verification_id, *, purposes=None, actor=None)  # Returns (verification, code_sent).  [raises RateLimitError]
def confirm(verification_id, code, *, purposes=None, actor=None)  # Check a code. On success the effect (verify, change email...) is applied.  [raises InvalidCodeError, TooManyAttemptsError]
def _apply(verification)  [raises VerificationError]
def make_reset_token(verification)
def reset_password(token, new_password)  # Set a new password using the token returned after a correct reset code.  [raises VerificationError]

## backend/verification/urls.py
  path('verify/<uuid:verification_id>/', VerifyCodeView.as_view(), name='verify_code')
  path('verify/<uuid:verification_id>/resend/', ResendVerificationView.as_view(), name='resend_verification')
  path('verify/<uuid:verification_id>/status/', VerificationStatusView.as_view(), name='verification_status')

## backend/verification/views.py
def tokens_for(user)
def sent_response(verification, code_sent, message='Verification code sent.')
class ConfirmMixin()  # `purposes` limits which verifications a URL accepts (None means any).
  purposes = None
  permission_classes = [AllowAny]
  throttle_scope = 'auth'
  def get_actor()
  def confirm(verification_id, code)  [calls services.confirm, services.make_reset_token]
  def resend(verification_id)  [calls services.resend]
class VerifyCodeView(ConfirmMixin, GenericAPIView)
  serializer_class = CodeSerializer
  def post(request, verification_id)
class ResendVerificationView(ConfirmMixin, GenericAPIView)
  serializer_class = EmptySerializer
  def post(request, verification_id)
class VerificationStatusView(RetrieveAPIView)
  permission_classes = [AllowAny]
  serializer_class = VerificationSerializer
  queryset = Verification.objects.all()
  lookup_url_kwarg = 'verification_id'
class ConfirmByBodyView(ConfirmMixin, GenericAPIView)
  serializer_class = VerificationCodeSerializer
  def post(request)
class ResendByBodyView(ConfirmMixin, GenericAPIView)
  serializer_class = VerificationIdSerializer
  def post(request)
