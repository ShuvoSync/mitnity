# events: events, guests, tickets, check-in

## backend/events/exceptions.py
class EventError(APIException)  # A rule was broken. DRF turns this into a JSON response.
  status_code = HTTP_409_CONFLICT
  default_code = 'event_error'
class EventLimitError(EventError)
  status_code = HTTP_403_FORBIDDEN
  default_code = 'event_limit'
class EventClosedError(EventError)
  default_code = 'event_closed'
class EventFullError(EventError)
  default_code = 'event_full'
class EventNotFullError(EventError)
  default_code = 'event_not_full'
class AlreadyCheckedInError(EventError)
  default_code = 'already_checked_in'
class InvalidTicketError(EventError)
  status_code = HTTP_404_NOT_FOUND
  default_code = 'invalid_ticket'
class TicketNotSentError(EventError)
  status_code = HTTP_503_SERVICE_UNAVAILABLE
  default_code = 'ticket_not_sent'

## backend/events/models.py
def new_ticket_code()
def validate_timezone(value)  [raises ValidationError]
class Currency(TextChoices)  # Only currencies with two decimals; payments counts in cents.
  AED = ('AED', 'UAE dirham')
  BDT = ('BDT', 'Bangladeshi taka')
  CAD = ('CAD', 'Canadian dollar')
  EUR = ('EUR', 'Euro')
  GBP = ('GBP', 'British pound')
  INR = ('INR', 'Indian rupee')
  PKR = ('PKR', 'Pakistani rupee')
  USD = ('USD', 'US dollar')
class Event(Model)
  class Status(TextChoices)
    DRAFT = ('draft', 'Draft')
    PUBLISHED = ('published', 'Published')
    CANCELLED = ('cancelled', 'Cancelled')
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  owner = ForeignKey(settings.AUTH_USER_MODEL, on_delete=CASCADE, related_name='events')
  title = CharField(max_length=120)
  slug = SlugField(max_length=140, unique=True)
  description = TextField(max_length=10000, blank=True)
  venue = CharField(max_length=255, blank=True)
  cover_image = ImageField(upload_to='events/%Y/%m/', null=True, blank=True)
  timezone = CharField(max_length=64, default='Asia/Dhaka', validators=[validate_timezone])
  starts_at = DateTimeField()
  ends_at = DateTimeField()
  capacity = PositiveIntegerField(null=True, blank=True)
  price = DecimalField(max_digits=8, decimal_places=2, default=0)
  currency = CharField(max_length=3, choices=Currency.choices, blank=True)
  status = CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
  created_at = DateTimeField(auto_now_add=True)
  updated_at = DateTimeField(auto_now=True)
  constraints = [CheckConstraint(condition=Q(ends_at__gt=F('starts_at')), name='event_ends_after_start'), CheckConstraint(c...
  def has_ended()
  def is_paid()
  def local_start()
  def in_local_time(time)
class EventHelper(Model)  # Someone who may check guests in. Works for the account with this email.
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  event = ForeignKey(Event, on_delete=CASCADE, related_name='helpers')
  email = EmailField()
  created_at = DateTimeField(auto_now_add=True)
  constraints = [UniqueConstraint(fields=['event', 'email'], name='one_helper_per_email')]
class Registration(Model)  # One guest at one event. The ticket code is what the QR code contains.
  class Status(TextChoices)
    JOINED = ('joined', 'Joined')
    PENDING = ('pending', 'Waiting for payment')
    WAITING = ('waiting', 'On the waiting list')
    CANCELLED = ('cancelled', 'Cancelled')
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  event = ForeignKey(Event, on_delete=CASCADE, related_name='registrations')
  name = CharField(max_length=100)
  email = EmailField()
  status = CharField(max_length=10, choices=Status.choices, default=Status.JOINED)
  ticket_code = CharField(max_length=64, unique=True, default=new_ticket_code)
  ticket_sent_at = DateTimeField(null=True, blank=True)
  reserved_until = DateTimeField(null=True, blank=True)
  waiting_since = DateTimeField(null=True, blank=True)
  reminder_sent_at = DateTimeField(null=True, blank=True)
  checked_in_at = DateTimeField(null=True, blank=True)
  created_at = DateTimeField(auto_now_add=True)
  constraints = [UniqueConstraint(fields=['event', 'email'], name='one_registration_per_email')]
  def has_place()

## backend/events/serializers.py
MIN_PRICE = {Currency.AED: 5, Currency.BDT: 100, Currency.CAD: 1, Currency.EUR: 1, Currency.GBP: 1, Currency.INR: 100, ...
class SingleLineField(CharField)  # Removes line breaks, which are not allowed in email subjects.
  def to_internal_value(data)
class EventSerializer(ModelSerializer)  # What the organizer sees and edits.
  title = SingleLineField(max_length=120)
  cover_image = SafeImageField(required=False, allow_null=True)
  capacity = IntegerField(min_value=1, max_value=100000, required=False, allow_null=True)
  price = DecimalField(max_digits=8, decimal_places=2, min_value=0, required=False)
  model = Event
  fields = ['id', 'title', 'slug', 'description', 'venue', 'cover_image', 'timezone', 'starts_at', 'ends_at', 'capacity', 'price', 'currency', 'status', 'created_at']
  def validate(attrs)  [raises ValidationError]
  def check_price(attrs)  [raises ValidationError]
class PublicEventSerializer(ModelSerializer)  # What anyone with the link sees. No owner details or guest numbers.
  model = Event
  fields = ['title', 'slug', 'description', 'venue', 'cover_image', 'timezone', 'starts_at', 'ends_at', 'price', 'currency', 'status']
class HelpedEventSerializer(PublicEventSerializer)  # What a helper sees: the public details and the ID needed to check in.
  fields = ['id', *PublicEventSerializer.Meta.fields]
class HelperSerializer(ModelSerializer)
  email = NormalizedEmailField()
  model = EventHelper
  fields = ['id', 'email', 'created_at']
class JoinSerializer(Serializer)
  name = SingleLineField(max_length=100)
  email = NormalizedEmailField()
class MessageSerializer(Serializer)
  message = CharField(read_only=True)
class GuestSerializer(ModelSerializer)  # For the organizer. Never includes the ticket code.
  model = Registration
  fields = ['id', 'name', 'email', 'status', 'checked_in_at', 'created_at']
class CheckInSerializer(Serializer)  # Send ticket_code (from the QR code) or guest_id (from the guest list).
  ticket_code = CharField(max_length=64, required=False)
  guest_id = UUIDField(required=False)
  def validate(attrs)  [raises ValidationError]
class TicketSerializer(ModelSerializer)  # For the guest who holds the ticket code.
  event = PublicEventSerializer(read_only=True)
  model = Registration
  fields = ['name', 'status', 'reserved_until', 'checked_in_at', 'event']

## backend/events/services.py
# All event rules. Views only read the request and call these functions.
Status = Registration.Status
RESEND_AFTER = timedelta(minutes=5)
REMIND_BEFORE = timedelta(hours=24)
MAX_HELPERS = 20
PAY_TIME = timedelta(hours=1)
PAY_TIME_FROM_WAITLIST = timedelta(hours=24)
PAY_TIME_FROM_WAITLIST_LATE = timedelta(hours=2)
IMPORTANT_FIELDS = ('starts_at', 'ends_at', 'timezone', 'venue')
def events_managed_by(user)  # Events the user owns. The rule for everything except the door.
def events_helped_by(user)  # Events where the user's own, proven email was added as a helper.
def events_open_at_door_to(user)  # Owner or helper: may see the guest list and check guests in.
def lock_event(event_id)
def _places_taken(event)  # Guests with a ticket, plus places kept for someone who is paying.
def _has_free_place(event)
def _is_full(event)  # Also full while people wait: a free place belongs to them first.
def _check_open(event)  [raises EventClosedError]
def _give_place(registration, pay_time)  # A free event gives the ticket now. A paid one keeps a place for a while.
def _send_place(registration)  # Email the ticket or the payment link. Call after the transaction.  [calls queue_task]
def _offer_free_places(event)  # Give free places to the waiting list, oldest first.
def create_event(owner, **data)  [raises EventLimitError; calls use_event_slot]
def update_event(event, **data)  [raises EventError; calls queue_task]
def publish(event)  [raises EventError]
def cancel_event(event)  # Close the event, tell everyone and give all money back.  [raises EventError; calls queue_task]
def delete_event(event)  [raises EventError; calls release_event_slot]
def add_helper(event, email)  # Says nothing about whether an account with this email exists.  [raises EventError]
def check_in(event, *, ticket_code=None, guest_id=None)  # By QR code, or by guest ID for someone found by name on the list.  [raises InvalidTicketError, EventClosedError, AlreadyCheckedInError]
def _start_again(event, registration, name, email)  # A new row, or the guest's old row with a new code.  [calls new_ticket_code]
def join(event, *, name, email)  # Add a guest and email the ticket, or the payment link for a paid event.  [raises TicketNotSentError, EventFullError]
def join_waitlist(event, *, name, email)  # Wait for a place. Like join(), it does not reveal who has joined.  [raises EventNotFullError; calls queue_task]
def cancel_registration(ticket_code)  # Give up a ticket, a kept place or a waiting list spot.  [raises InvalidTicketError, AlreadyCheckedInError, EventClosedError]
def hold_for_payment(ticket_code, minutes)  # Keep the place at least this long. Returns the registration.  [raises InvalidTicketError]
def confirm_paid(event, registration_id)  # The money arrived. Returns False if it must be given back.
def send_ticket(registration_id)
def update_places()  # Free places that were not paid for, fill them, and resend failed emails.
def send_reminders()  # Remind guests one day before. Who joined later just got the ticket.  [calls queue_task]

## backend/events/tasks.py
RETRY = {'autoretry_for': (Exception,), 'retry_backoff': 10, 'max_retries': 3, 'ignore_result': True}
def _get(registration_id)
def _send(registration, template, subject, *, with_qr=False)  [calls qr_png]
def send_ticket_email(registration_id)
def send_payment_email(registration_id)
def send_waitlist_email(registration_id)
def send_reminder_email(registration_id)
def send_change_email(registration_id)
def send_cancellation_email(registration_id)
def send_refund_email(registration_id)  # For money that arrived when no place could be given.
def update_places()
def send_reminders()

## backend/events/tests.py
full flow; other users cannot touch the event; ticket only works at its own event; event limit and deleting a draft; validation and protected fields; capacity and joining twice; cannot lower capacity below guests; guest cancels and joins again with new ticket; cancelling event tells guests and closes it; join can be retried when email queue is down; join is rate limited; cover image is checked; helper can check in but not manage; unverified or other event helper is refused; check in needs exactly one kind of id; guest search and export; reminder is sent once one day before; guests hear about important changes only; next in line gets the free place; more capacity helps the list and nobody can jump it; waiting guest cannot check in and can leave; ticket is sent later when the queue was down; last place is given once; event limit holds

## backend/events/tickets.py
def qr_png(ticket_code)  # The QR code of a ticket, as PNG bytes.

## backend/events/urls.py
  path('events/', views.EventListView.as_view(), name='list')
  path('events/<uuid:event_id>/', views.EventDetailView.as_view(), name='detail')
  path('events/<uuid:event_id>/publish/', views.EventActionView.as_view(service=services.publish), name='publish')
  path('events/<uuid:event_id>/cancel/', views.EventActionView.as_view(service=services.cancel_event), name='cancel')
  path('events/<uuid:event_id>/helpers/', views.HelperListView.as_view(), name='helpers')
  path('events/<uuid:event_id>/helpers/<uuid:helper_id>/', views.HelperDetailView.as_view(), name='helper')
  path('events/<uuid:event_id>/guests/export/', views.GuestExportView.as_view(), name='guests-export')
  path('events/helping/', views.HelpedEventsView.as_view(), name='helping')
  path('events/<uuid:event_id>/guests/', views.GuestListView.as_view(), name='guests')
  path('events/<uuid:event_id>/check-in/', views.CheckInView.as_view(), name='check-in')
  path('e/<slug:slug>/', views.PublicEventView.as_view(), name='public')
  path('e/<slug:slug>/join/', views.JoinView.as_view(), name='join')
  path('e/<slug:slug>/waitlist/', views.WaitlistView.as_view(), name='waitlist')
  path('tickets/<str:ticket_code>/', views.TicketView.as_view(), name='ticket')
  path('tickets/<str:ticket_code>/cancel/', views.CancelTicketView.as_view(), name='cancel-ticket')

## backend/events/views.py
class Pagination(PageNumberPagination)
  page_size = 50
class OrganizerMixin()  # Other people's events give 404, so their existence is not revealed.
  permission_classes = [IsAuthenticated, IsVerifiedUser]
  serializer_class = EventSerializer
  lookup_url_kwarg = 'event_id'
  def get_events()  [calls services.events_managed_by]
  def get_queryset()
  def get_event()
class DoorMixin(OrganizerMixin)  # For the organizer and the helpers of the event.
  def get_events()  [calls services.events_open_at_door_to]
class EventListView(OrganizerMixin, ListCreateAPIView)
  pagination_class = Pagination
  def perform_create(serializer)  [calls services.create_event]
class EventDetailView(OrganizerMixin, RetrieveUpdateDestroyAPIView)
  def perform_update(serializer)  [calls services.update_event]
  def perform_destroy(event)  [calls services.delete_event]
class EventActionView(OrganizerMixin, GenericAPIView)  # Publish or cancel. The URL chooses which service runs.
  service = None
  def post(request, event_id)
class HelperListView(OrganizerMixin, ListCreateAPIView)
  serializer_class = HelperSerializer
  def get_queryset()
  def perform_create(serializer)  [calls services.add_helper]
class HelperDetailView(OrganizerMixin, DestroyAPIView)
  serializer_class = HelperSerializer
  lookup_url_kwarg = 'helper_id'
  def get_queryset()
def safe_cell(value)  # A cell starting with = + - @ would run as a formula in Excel.
class GuestExportView(OrganizerMixin, GenericAPIView)  # The whole guest list as a file. Only for the organizer, not helpers.
  def get(request, event_id)
class HelpedEventsView(ListAPIView)  # Events where I am a helper.
  permission_classes = [IsAuthenticated, IsVerifiedUser]
  serializer_class = HelpedEventSerializer
  pagination_class = Pagination
  def get_queryset()  [calls services.events_helped_by]
class GuestListView(DoorMixin, ListAPIView)
  serializer_class = GuestSerializer
  pagination_class = Pagination
  def get_queryset()
class CheckInView(DoorMixin, GenericAPIView)
  serializer_class = CheckInSerializer
  def post(request, event_id)  [calls services.check_in]
class PublicEventView(RetrieveAPIView)
  permission_classes = [AllowAny]
  serializer_class = PublicEventSerializer
  queryset = Event.objects.exclude(status=Event.Status.DRAFT)
  lookup_field = 'slug'
class JoinView(GenericAPIView)
  permission_classes = [AllowAny]
  serializer_class = JoinSerializer
  queryset = PublicEventView.queryset
  lookup_field = 'slug'
  throttle_scope = 'join'
  def post(request, slug)
  def answer(event, data)  [calls services.join]
class WaitlistView(JoinView)  # For a full event. JoinView answers event_full first.
  def answer(event, data)  [calls services.join_waitlist]
class TicketView(RetrieveAPIView)
  permission_classes = [AllowAny]
  serializer_class = TicketSerializer
  queryset = Registration.objects.select_related('event')
  lookup_field = 'ticket_code'
class CancelTicketView(GenericAPIView)
  permission_classes = [AllowAny]
  serializer_class = MessageSerializer
  def post(request, ticket_code)  [calls services.cancel_registration]
