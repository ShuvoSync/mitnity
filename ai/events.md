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
  status = CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
  created_at = DateTimeField(auto_now_add=True)
  updated_at = DateTimeField(auto_now=True)
  constraints = [CheckConstraint(condition=Q(ends_at__gt=F('starts_at')), name='event_ends_after_start')]
  def has_ended()
  def local_start()
class Registration(Model)  # One guest at one event. The ticket code is what the QR code contains.
  class Status(TextChoices)
    JOINED = ('joined', 'Joined')
    CANCELLED = ('cancelled', 'Cancelled')
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  event = ForeignKey(Event, on_delete=CASCADE, related_name='registrations')
  name = CharField(max_length=100)
  email = EmailField()
  status = CharField(max_length=10, choices=Status.choices, default=Status.JOINED)
  ticket_code = CharField(max_length=64, unique=True, default=new_ticket_code)
  ticket_sent_at = DateTimeField(null=True, blank=True)
  checked_in_at = DateTimeField(null=True, blank=True)
  created_at = DateTimeField(auto_now_add=True)
  constraints = [UniqueConstraint(fields=['event', 'email'], name='one_registration_per_email')]

## backend/events/serializers.py
class SingleLineField(CharField)  # Removes line breaks, which are not allowed in email subjects.
  def to_internal_value(data)
class EventSerializer(ModelSerializer)  # What the organizer sees and edits.
  title = SingleLineField(max_length=120)
  cover_image = SafeImageField(required=False, allow_null=True)
  capacity = IntegerField(min_value=1, max_value=100000, required=False, allow_null=True)
  model = Event
  fields = ['id', 'title', 'slug', 'description', 'venue', 'cover_image', 'timezone', 'starts_at', 'ends_at', 'capacity', 'status', 'created_at']
  def validate(attrs)  [raises ValidationError]
class PublicEventSerializer(ModelSerializer)  # What anyone with the link sees. No owner details or guest numbers.
  model = Event
  fields = ['title', 'slug', 'description', 'venue', 'cover_image', 'timezone', 'starts_at', 'ends_at', 'status']
class JoinSerializer(Serializer)
  name = SingleLineField(max_length=100)
  email = NormalizedEmailField()
class MessageSerializer(Serializer)
  message = CharField(read_only=True)
class GuestSerializer(ModelSerializer)  # For the organizer. Never includes the ticket code.
  model = Registration
  fields = ['id', 'name', 'email', 'status', 'checked_in_at', 'created_at']
class CheckInSerializer(Serializer)
  ticket_code = CharField(max_length=64)
class TicketSerializer(ModelSerializer)  # For the guest who holds the ticket code.
  event = PublicEventSerializer(read_only=True)
  model = Registration
  fields = ['name', 'status', 'checked_in_at', 'event']

## backend/events/services.py
# All event rules. Views only read the request and call these functions.
RESEND_AFTER = timedelta(minutes=5)
def events_managed_by(user)  # The one access rule. Team members can be added here later.
def _lock(event)
def _guest_count(event)
def create_event(owner, **data)  [raises EventLimitError; calls use_event_slot]
def update_event(event, **data)  [raises EventError]
def publish(event)  [raises EventError]
def cancel_event(event)  [raises EventError; calls queue_task]
def delete_event(event)  [raises EventError; calls release_event_slot]
def check_in(event, ticket_code)  [raises InvalidTicketError, EventClosedError, AlreadyCheckedInError]
def join(event, *, name, email)  # Add a guest and email the ticket.  [raises TicketNotSentError, EventClosedError, EventFullError; calls queue_task, new_ticket_code]
def cancel_registration(ticket_code)  [raises InvalidTicketError, AlreadyCheckedInError]

## backend/events/tasks.py
RETRY = {'autoretry_for': (Exception,), 'retry_backoff': 10, 'max_retries': 3, 'ignore_result': True}
def _email(registration, template, subject)
def send_ticket_email(registration_id)  [calls qr_png]
def send_cancellation_email(registration_id)

## backend/events/tests.py
full flow; other users cannot touch the event; ticket only works at its own event; event limit and deleting a draft; validation and protected fields; capacity and joining twice; cannot lower capacity below guests; guest cancels and joins again with new ticket; cancelling event tells guests and closes it; join can be retried when email queue is down; join is rate limited; cover image is checked; last place is given once; event limit holds

## backend/events/tickets.py
def qr_png(ticket_code)  # The QR code of a ticket, as PNG bytes.

## backend/events/urls.py
  path('events/', views.EventListView.as_view(), name='list')
  path('events/<uuid:event_id>/', views.EventDetailView.as_view(), name='detail')
  path('events/<uuid:event_id>/publish/', views.EventActionView.as_view(service=services.publish), name='publish')
  path('events/<uuid:event_id>/cancel/', views.EventActionView.as_view(service=services.cancel_event), name='cancel')
  path('events/<uuid:event_id>/guests/', views.GuestListView.as_view(), name='guests')
  path('events/<uuid:event_id>/check-in/', views.CheckInView.as_view(), name='check-in')
  path('e/<slug:slug>/', views.PublicEventView.as_view(), name='public')
  path('e/<slug:slug>/join/', views.JoinView.as_view(), name='join')
  path('tickets/<str:ticket_code>/', views.TicketView.as_view(), name='ticket')
  path('tickets/<str:ticket_code>/cancel/', views.CancelTicketView.as_view(), name='cancel-ticket')

## backend/events/views.py
class Pagination(PageNumberPagination)
  page_size = 50
class OrganizerMixin()  # Other people's events give 404, so their existence is not revealed.
  permission_classes = [IsAuthenticated, IsVerifiedUser]
  serializer_class = EventSerializer
  lookup_url_kwarg = 'event_id'
  def get_queryset()  [calls services.events_managed_by]
class EventListView(OrganizerMixin, ListCreateAPIView)
  pagination_class = Pagination
  def perform_create(serializer)  [calls services.create_event]
class EventDetailView(OrganizerMixin, RetrieveUpdateDestroyAPIView)
  def perform_update(serializer)  [calls services.update_event]
  def perform_destroy(event)  [calls services.delete_event]
class EventActionView(OrganizerMixin, GenericAPIView)  # Publish or cancel. The URL chooses which service runs.
  service = None
  def post(request, event_id)
class GuestListView(OrganizerMixin, ListAPIView)
  serializer_class = GuestSerializer
  pagination_class = Pagination
  def get_queryset()
class CheckInView(OrganizerMixin, GenericAPIView)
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
  def post(request, slug)  [calls services.join]
class TicketView(RetrieveAPIView)
  permission_classes = [AllowAny]
  serializer_class = TicketSerializer
  queryset = Registration.objects.select_related('event')
  lookup_field = 'ticket_code'
class CancelTicketView(GenericAPIView)
  permission_classes = [AllowAny]
  serializer_class = MessageSerializer
  def post(request, ticket_code)  [calls services.cancel_registration]
