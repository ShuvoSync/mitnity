# payments: paid tickets through Stripe, refunds, sales

## backend/payments/exceptions.py
class PaymentUnavailableError(APIException)
  status_code = HTTP_503_SERVICE_UNAVAILABLE
  default_code = 'payment_unavailable'
class InvalidWebhookError(APIException)
  status_code = HTTP_400_BAD_REQUEST
  default_code = 'invalid_webhook'

## backend/payments/models.py
class Payment(Model)  # One attempt to pay for one ticket. Card details never reach us.
  class Status(TextChoices)
    PENDING = ('pending', 'Pending')
    FAILED = ('failed', 'Could not start')
    PAID = ('paid', 'Paid')
    REFUNDING = ('refunding', 'Refund on its way')
    REFUNDED = ('refunded', 'Refunded')
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  registration = ForeignKey(Registration, on_delete=PROTECT, related_name='payments')
  amount = DecimalField(max_digits=8, decimal_places=2)
  currency = CharField(max_length=3, choices=Currency.choices)
  status = CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
  checkout_url = TextField(blank=True)
  expires_at = DateTimeField()
  payment_intent = CharField(max_length=255, blank=True)
  created_at = DateTimeField(auto_now_add=True)
  updated_at = DateTimeField(auto_now=True)
  paid_at = DateTimeField(null=True, blank=True)
  refunded_at = DateTimeField(null=True, blank=True)

## backend/payments/serializers.py
class SalesSerializer(Serializer)
  currency = CharField()
  tickets_sold = IntegerField()
  sold_amount = DecimalField(max_digits=12, decimal_places=2)
  refunds = IntegerField()
  refunded_amount = DecimalField(max_digits=12, decimal_places=2)

## backend/payments/services.py
# All payment rules.
Status = Payment.Status
PAGE_MINUTES = 31
HOLD_MINUTES = 40
def start_checkout(ticket_code)  # Returns the address of the payment page.  [raises PaymentUnavailableError; calls events.hold_for_payment, stripe_api.create_checkout]
def handle_webhook(body, signature)  [calls stripe_api.read_paid_webhook, events.lock_event, events.confirm_paid, events.send_ticket, queue_task]
def mark_for_refund(registration_ids)  # Call inside a transaction, then pass the result to send_refunds().
def send_refunds(payment_ids)  [calls queue_task]
def refund(payment_id)  [calls stripe_api.refund]
def retry_refunds()
def sales(event)  # What the organizer sold. Fees of the payment company are not included.

## backend/payments/stripe_api.py
# The only file that talks to Stripe. To use another payment company, write the same three functions for it; nothing el...
def _key()  [raises PaymentUnavailableError]
def create_checkout(payment, *, title, email)  # Returns the address of Stripe's payment page.
def refund(payment)  # Give everything back. Safe to repeat: Stripe never refunds twice.  [raises RuntimeError]
def read_paid_webhook(body, signature)  # Returns (payment_id, payment_intent), or None for other messages.  [raises PaymentUnavailableError, InvalidWebhookError]

## backend/payments/tasks.py
def refund_payment(payment_id)
def retry_refunds()

## backend/payments/tests.py
ticket only after payment; fake webhooks are refused; opening the link twice reuses the page; paying twice gives one payment back; unpaid place goes to the waiting list; cancelled ticket is refunded until the event starts; cancelling the event refunds everyone; failed refund is tried again; stripe outage can be retried; price rules; only the owner sees sales; late payments for the last place

## backend/payments/urls.py
  path('pay/<str:ticket_code>/', views.PayView.as_view(), name='pay')
  path('payments/done/', views.PaymentDoneView.as_view(), name='done')
  path('payments/webhook/', views.StripeWebhookView.as_view(), name='webhook')
  path('events/<uuid:event_id>/sales/', views.SalesView.as_view(), name='sales')

## backend/payments/views.py
class PayView(APIView)  # The link in the email. Sends the guest to the payment page.
  permission_classes = [AllowAny]
  throttle_scope = 'join'
  def get(request, ticket_code)  [calls services.start_checkout]
class PaymentDoneView(GenericAPIView)  # Shown after the payment page until there is a frontend. Proves nothing.
  permission_classes = [AllowAny]
  serializer_class = MessageSerializer
  def get(request)
class StripeWebhookView(APIView)  # Stripe calls this. The signature check replaces the login.
  authentication_classes = []
  permission_classes = [AllowAny]
  throttle_classes = []
  def post(request)  [calls services.handle_webhook]
class SalesView(OrganizerMixin, GenericAPIView)  # Only for the organizer, not helpers.
  serializer_class = SalesSerializer
  def get(request, event_id)  [calls services.sales]
