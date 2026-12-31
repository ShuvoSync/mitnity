# payments: paid tickets through Stripe, refunds, sales

## backend/payments/exceptions.py
class PaymentUnavailableError(APIException)
  status_code = HTTP_503_SERVICE_UNAVAILABLE
  default_code = 'payment_unavailable'
class InvalidWebhookError(APIException)
  status_code = HTTP_400_BAD_REQUEST
  default_code = 'invalid_webhook'

## backend/payments/models.py
class Payment(Model)  # One attempt to pay for one order. Card details never reach us.
  class Status(TextChoices)
    PENDING = ('pending', 'Pending')
    FAILED = ('failed', 'Could not start')
    PAID = ('paid', 'Paid')
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  order = ForeignKey(Order, on_delete=PROTECT, related_name='payments')
  amount = DecimalField(max_digits=10, decimal_places=2)
  currency = CharField(max_length=3, choices=Currency.choices)
  status = CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
  checkout_url = TextField(blank=True)
  expires_at = DateTimeField()
  payment_intent = CharField(max_length=255, blank=True)
  created_at = DateTimeField(auto_now_add=True)
  updated_at = DateTimeField(auto_now=True)
  paid_at = DateTimeField(null=True, blank=True)
class Refund(Model)  # Money going back. A payment can have several, one per cancelled ticket.
  class Status(TextChoices)
    PENDING = ('pending', 'On its way')
    DONE = ('done', 'Done')
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  payment = ForeignKey(Payment, on_delete=PROTECT, related_name='refunds')
  amount = DecimalField(max_digits=10, decimal_places=2)
  status = CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
  created_at = DateTimeField(auto_now_add=True)
  done_at = DateTimeField(null=True, blank=True)

## backend/payments/serializers.py
class SoldTypeSerializer(Serializer)
  name = CharField()
  price = DecimalField(max_digits=8, decimal_places=2)
  valid = IntegerField()
class SalesSerializer(Serializer)
  currency = CharField()
  received_amount = DecimalField(max_digits=12, decimal_places=2)
  refunded_amount = DecimalField(max_digits=12, decimal_places=2)
  net_amount = DecimalField(max_digits=12, decimal_places=2)
  tickets = SoldTypeSerializer(many=True)

## backend/payments/services.py
# All payment rules.
Status = Payment.Status
PAGE_MINUTES = 31
def open_page(order)  # The payment that the guest can still finish, or None.
def start_checkout(order)  # Returns the address of the payment page.  [raises PaymentUnavailableError; calls stripe_api.create_checkout]
def handle_webhook(body, signature)  [calls stripe_api.read_paid_webhook, orders.lock_event, orders.confirm_paid, orders.send_order_email, queue_task, orders.Order.objects.get]
def add_refund(order, amount)  # Plan to give back this much. Never more than was paid.
def send_refunds(refunds)  [calls queue_task]
def refund(refund_id)  [calls stripe_api.refund]
def retry_refunds()
def sales(event)  # What the organizer sold. Fees of the payment company are not included.

## backend/payments/stripe_api.py
# The only file that talks to Stripe. To use another payment company, write the same three functions for it; nothing el...
def _key()  [raises PaymentUnavailableError]
def create_checkout(payment, *, return_url)  # Returns the address of Stripe's payment page.
def refund(refund)  # Safe to repeat: first asks Stripe whether this refund already exists.  [raises RuntimeError]
def read_paid_webhook(body, signature)  # Returns (payment_id, payment_intent), or None for other messages.  [raises PaymentUnavailableError, InvalidWebhookError]

## backend/payments/tasks.py
def send_refund(refund_id)
def retry_refunds()

## backend/payments/tests.py
tickets only after payment; page sends the guest to stripe; fake webhooks are refused; opening the link twice reuses the page; paying twice gives one payment back; unpaid place goes to the waiting list; each cancelled ticket is refunded until the event starts; cancelling the event refunds everyone once; failed refund is tried again but never sent twice; places are not kept forever without paying; stripe outage can be retried; price rules; only the owner sees sales; late payments for the last place

## backend/payments/urls.py
  path('payments/webhook/', views.StripeWebhookView.as_view(), name='webhook')
  path('events/<uuid:event_id>/sales/', views.SalesView.as_view(), name='sales')

## backend/payments/views.py
class StripeWebhookView(APIView)  # Stripe calls this. The signature check replaces the login.
  authentication_classes = []
  permission_classes = [AllowAny]
  throttle_classes = []
  def post(request)  [calls services.handle_webhook]
class SalesView(OrganizerMixin, GenericAPIView)  # Only for the organizer, not helpers.
  serializer_class = SalesSerializer
  def get(request, event_id)  [calls services.sales]
