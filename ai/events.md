# events: events, search, ticket types, orders, tickets, waiting list, check-in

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
class InvalidOrderError(EventError)
  status_code = HTTP_404_NOT_FOUND
  default_code = 'invalid_order'
class TooManyTicketsError(EventError)
  default_code = 'too_many_tickets'
class InvalidPriceError(EventError)
  status_code = HTTP_400_BAD_REQUEST
  default_code = 'invalid_price'

## backend/events/models.py
def new_ticket_code()
def new_order_code()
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
  class Category(TextChoices)
    ARTS = ('arts', 'Arts and culture')
    BUSINESS = ('business', 'Business')
    COMMUNITY = ('community', 'Community')
    EDUCATION = ('education', 'Education')
    FAMILY = ('family', 'Family')
    FOOD = ('food', 'Food and drink')
    HEALTH = ('health', 'Health and wellness')
    MUSIC = ('music', 'Music')
    RELIGION = ('religion', 'Religion')
    SPORTS = ('sports', 'Sports')
    TECH = ('tech', 'Technology')
    OTHER = ('other', 'Other')
  class Format(TextChoices)
    IN_PERSON = ('in_person', 'In person')
    ONLINE = ('online', 'Online')
  class Visibility(TextChoices)
    UNLISTED = ('unlisted', 'Only people with the link')
    PUBLIC = ('public', 'Shown in search')
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  owner = ForeignKey(settings.AUTH_USER_MODEL, on_delete=CASCADE, related_name='events')
  title = CharField(max_length=120)
  slug = SlugField(max_length=140, unique=True)
  description = TextField(max_length=10000, blank=True)
  category = CharField(max_length=10, choices=Category.choices, default=Category.OTHER)
  format = CharField(max_length=10, choices=Format.choices, default=Format.IN_PERSON)
  visibility = CharField(max_length=10, choices=Visibility.choices, default=Visibility.UNLISTED)
  venue = CharField(max_length=255, blank=True)
  city = CharField(max_length=100, blank=True)
  online_url = URLField(max_length=500, blank=True)
  cover_image = ImageField(upload_to='events/%Y/%m/', null=True, blank=True)
  timezone = CharField(max_length=64, default='Asia/Dhaka', validators=[validate_timezone])
  starts_at = DateTimeField()
  ends_at = DateTimeField()
  capacity = PositiveIntegerField(null=True, blank=True)
  currency = CharField(max_length=3, choices=Currency.choices, blank=True)
  status = CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
  created_at = DateTimeField(auto_now_add=True)
  updated_at = DateTimeField(auto_now=True)
  indexes = [Index(fields=['status', 'visibility', 'starts_at'])]
  constraints = [CheckConstraint(condition=Q(ends_at__gt=F('starts_at')), name='event_ends_after_start')]
  def has_ended()
  def local_start()
  def in_local_time(time)  # For showing only. Without a time zone in it, because templates would otherwise change it to the time zone of the server.
class EventHelper(Model)  # Someone who may check guests in. Works for the account with this email.
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  event = ForeignKey(Event, on_delete=CASCADE, related_name='helpers')
  email = EmailField()
  created_at = DateTimeField(auto_now_add=True)
  constraints = [UniqueConstraint(fields=['event', 'email'], name='one_helper_per_email')]
class TicketType(Model)  # For example Regular, VIP or Early Bird.
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  event = ForeignKey(Event, on_delete=CASCADE, related_name='ticket_types')
  name = CharField(max_length=60)
  description = CharField(max_length=300, blank=True)
  price = DecimalField(max_digits=8, decimal_places=2, default=0)
  places = PositiveIntegerField(null=True, blank=True)
  sales_start = DateTimeField(null=True, blank=True)
  sales_end = DateTimeField(null=True, blank=True)
  created_at = DateTimeField(auto_now_add=True)
  constraints = [UniqueConstraint(fields=['event', 'name'], name='one_ticket_type_per_name')]
  def on_sale()
class Order(Model)  # What one person asked for in one go: one or more tickets.
  class Status(TextChoices)
    NEW = ('new', 'Email not confirmed')
    WAITING = ('waiting', 'On the waiting list')
    PAYING = ('paying', 'Waiting for payment')
    CONFIRMED = ('confirmed', 'Confirmed')
    CANCELLED = ('cancelled', 'Cancelled')
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  event = ForeignKey(Event, on_delete=CASCADE, related_name='orders')
  code = CharField(max_length=64, unique=True, default=new_order_code)
  name = CharField(max_length=100)
  email = EmailField()
  status = CharField(max_length=10, choices=Status.choices, default=Status.NEW)
  waitlist = BooleanField(default=False)
  requested_at = DateTimeField(default=timezone.now)
  waiting_since = DateTimeField(null=True, blank=True)
  reserved_until = DateTimeField(null=True, blank=True)
  confirmed_at = DateTimeField(null=True, blank=True)
  email_sent_at = DateTimeField(null=True, blank=True)
  reminder_sent_at = DateTimeField(null=True, blank=True)
  created_at = DateTimeField(auto_now_add=True)
  indexes = [Index(fields=['event', 'status'])]
  constraints = [UniqueConstraint(fields=['event', 'email'], condition=Q(status='new'), name='one_new_order_per_email')]
  def total()
  def is_paid()
class OrderItem(Model)  # The price is copied, so a later change does not affect this order.
  order = ForeignKey(Order, on_delete=CASCADE, related_name='items')
  ticket_type = ForeignKey(TicketType, on_delete=RESTRICT, related_name='order_items')
  quantity = PositiveSmallIntegerField()
  unit_price = DecimalField(max_digits=8, decimal_places=2)
  constraints = [UniqueConstraint(fields=['order', 'ticket_type'], name='one_item_per_ticket_type')]
class Registration(Model)  # One ticket. It exists only after the order is confirmed (and paid).
  class Status(TextChoices)
    JOINED = ('joined', 'Joined')
    CANCELLED = ('cancelled', 'Cancelled')
  id = UUIDField(primary_key=True, default=uuid.uuid4)
  event = ForeignKey(Event, on_delete=CASCADE, related_name='registrations')
  order = ForeignKey(Order, on_delete=CASCADE, related_name='tickets')
  ticket_type = ForeignKey(TicketType, on_delete=RESTRICT, related_name='tickets')
  name = CharField(max_length=100)
  email = EmailField()
  price = DecimalField(max_digits=8, decimal_places=2, default=0)
  status = CharField(max_length=10, choices=Status.choices, default=Status.JOINED)
  ticket_code = CharField(max_length=64, unique=True, default=new_ticket_code)
  checked_in_at = DateTimeField(null=True, blank=True)
  created_at = DateTimeField(auto_now_add=True)
  indexes = [Index(fields=['event', 'status'])]

## backend/events/orders.py
# Everything about places, orders and tickets.
Status = Order.Status
Ticket = Registration.Status
MAX_TICKETS = 10
MAX_PAYMENT_TRIES = 3
RESEND_AFTER = timedelta(minutes=5)
REMIND_BEFORE = timedelta(hours=24)
LINK_WORKS_FOR = timedelta(hours=24)
PAY_TIME = timedelta(minutes=40)
PAY_TIME_FROM_WAITLIST = timedelta(hours=24)
PAY_TIME_FROM_WAITLIST_LATE = timedelta(hours=2)
def lock_event(event_id)
def places_taken(event)  # Per ticket type: tickets, plus places kept for someone who is paying.
def fits(event, wanted, taken=None)  # wanted: {ticket_type: quantity}
def _wanted(order)
def _check_open(event)  [raises EventClosedError]
def _check_payable(total)  [raises EventClosedError]
def tidy(event)  # Free places that were not paid for and offer them to the waiting list.
def _take_places(order, pay_time)  # Only call this when the order fits. The caller saves the order.
def _make_tickets(order)
EMAILS = {Status.NEW: send_confirm_email, Status.PAYING: send_offer_email, Status.WAITING: send_waitlist_email, Stat...
def send_order_email(order)  # The email that belongs to the current status. Call after the transaction.  [calls queue_task]
def send_all(orders)
def _choose(event, items)  # Turns the request into {ticket_type: quantity}. No items means one ticket, which only works if there is one type to c...  [raises EventClosedError, TooManyTicketsError, EventError]
def place_order(event, *, name, email, items=None, waitlist=False)  # Remember what the guest wants and email a link to confirm it.  [raises TicketNotSentError, EventFullError, EventNotFullError]
def get_order(code)  [raises InvalidOrderError]
def orders_of(user)  # Orders made with the user's own, proven email. Latest event first.
def _check_limit(event, order)  [raises TooManyTicketsError]
def confirm_order(code, *, waitlist=False)  # The guest used the link. Safe to repeat.  [raises InvalidOrderError, EventClosedError, EventFullError]
def _cancel_tickets(event, order, tickets)  # Returns the refunds to send. Call with the event locked.  [raises EventClosedError, AlreadyCheckedInError]
def cancel_order(code)  # Give up everything in the order. Money goes back in full.  [raises InvalidOrderError]
def cancel_ticket(ticket_code)  # Give up one ticket. The others in the order stay valid.  [raises InvalidTicketError]
def confirm_paid(event, order_id)  # The money arrived. Returns False if it must be given back.
def update_places()  # Keep the waiting lists moving, resend failed emails, delete old requests.
def send_reminders()  # Remind guests one day before. Who ordered later just got the tickets.  [calls queue_task]

## backend/events/prices.py
# What a ticket may cost.
MIN_PRICE = {Currency.AED: 5, Currency.BDT: 100, Currency.CAD: 1, Currency.EUR: 1, Currency.GBP: 1, Currency.INR: 100, ...
def check_price(price, currency)  [raises InvalidPriceError]

## backend/events/serializers.py
class SingleLineField(CharField)  # Removes line breaks, which are not allowed in email subjects.
  def to_internal_value(data)
class EventSerializer(ModelSerializer)  # What the organizer sees and edits.
  title = SingleLineField(max_length=120)
  cover_image = SafeImageField(required=False, allow_null=True)
  capacity = IntegerField(min_value=1, max_value=100000, required=False, allow_null=True)
  city = SingleLineField(max_length=100, required=False, allow_blank=True)
  model = Event
  fields = ['id', 'title', 'slug', 'description', 'category', 'format', 'venue', 'city', 'online_url', 'visibility', 'cover_image', 'timezone', 'starts_at', 'ends_at', 'capacity', 'currency', 'status', 'created_at']
  def validate(attrs)  [raises ValidationError]
class TicketTypeSerializer(ModelSerializer)  # What the organizer sees and edits.
  name = SingleLineField(max_length=60)
  price = DecimalField(max_digits=8, decimal_places=2, min_value=0, required=False)
  places = IntegerField(min_value=0, max_value=100000, required=False, allow_null=True)
  model = TicketType
  fields = ['id', 'name', 'description', 'price', 'places', 'sales_start', 'sales_end', 'on_sale']
  def validate(attrs)  [raises ValidationError]
class PublicEventSerializer(ModelSerializer)  # What anyone with the link sees. No owner details or guest numbers.
  model = Event
  fields = ['title', 'slug', 'description', 'category', 'format', 'venue', 'city', 'cover_image', 'timezone', 'starts_at', 'ends_at', 'currency', 'status']
class PublicTicketTypeSerializer(ModelSerializer)
  sold_out = SerializerMethodField()
  model = TicketType
  fields = ['id', 'name', 'description', 'price', 'sales_start', 'sales_end', 'on_sale', 'sold_out']
  def get_sold_out(kind)  [calls orders.fits]
class PublicEventDetailSerializer(PublicEventSerializer)  # The event page: also the ticket types.
  ticket_types = SerializerMethodField()
  fields = [*PublicEventSerializer.Meta.fields, 'visibility', 'ticket_types']
  def get_ticket_types(event)  [calls orders.places_taken]
class FoundEventSerializer(PublicEventSerializer)  # A search result.
  from_price = DecimalField(max_digits=8, decimal_places=2, read_only=True, allow_null=True)
  fields = [*PublicEventSerializer.Meta.fields, 'from_price']
class HelpedEventSerializer(PublicEventSerializer)  # What a helper sees: the public details and the ID needed to check in.
  fields = ['id', *PublicEventSerializer.Meta.fields]
class HelperSerializer(ModelSerializer)
  email = NormalizedEmailField()
  model = EventHelper
  fields = ['id', 'email', 'created_at']
class ChosenTicketSerializer(Serializer)
  ticket_type = UUIDField()
  quantity = IntegerField(min_value=1, max_value=orders.MAX_TICKETS)
class JoinSerializer(Serializer)  # `items` may be left out if the event has only one ticket type.
  name = SingleLineField(max_length=100)
  email = NormalizedEmailField()
  items = ChosenTicketSerializer(many=True, required=False, max_length=20)
class MessageSerializer(Serializer)
  message = CharField(read_only=True)
class GuestSerializer(ModelSerializer)  # One ticket, for the organizer. Never includes the ticket code.
  ticket_type = CharField(source='ticket_type.name', read_only=True)
  model = Registration
  fields = ['id', 'name', 'email', 'ticket_type', 'status', 'checked_in_at', 'created_at']
class CheckInSerializer(Serializer)  # Send ticket_code (from the QR code) or guest_id (from the guest list).
  ticket_code = CharField(max_length=64, required=False)
  guest_id = UUIDField(required=False)
  def validate(attrs)  [raises ValidationError]
class TicketSerializer(ModelSerializer)  # For the guest who holds the ticket code.
  event = PublicEventSerializer(read_only=True)
  ticket_type = CharField(source='ticket_type.name', read_only=True)
  online_url = SerializerMethodField()
  model = Registration
  fields = ['name', 'ticket_type', 'status', 'checked_in_at', 'online_url', 'event']
  def get_online_url(ticket)
class OrderItemSerializer(ModelSerializer)
  ticket_type = CharField(source='ticket_type.name', read_only=True)
  model = OrderItem
  fields = ['ticket_type', 'quantity', 'unit_price']
class OrganizerOrderSerializer(ModelSerializer)  # For the organizer. Never includes the secret code.
  items = OrderItemSerializer(many=True, read_only=True)
  total = DecimalField(max_digits=10, decimal_places=2, read_only=True)
  model = Order
  fields = ['id', 'name', 'email', 'status', 'items', 'total', 'reserved_until', 'created_at']
class OrderTicketSerializer(ModelSerializer)
  ticket_type = CharField(source='ticket_type.name', read_only=True)
  model = Registration
  fields = ['ticket_code', 'ticket_type', 'status', 'checked_in_at']
class OrderSerializer(ModelSerializer)  # For the guest who holds the order code.
  items = OrderItemSerializer(many=True, read_only=True)
  tickets = OrderTicketSerializer(many=True, read_only=True)
  total = DecimalField(max_digits=10, decimal_places=2, read_only=True)
  event = PublicEventSerializer(read_only=True)
  checkout_url = SerializerMethodField()
  model = Order
  fields = ['name', 'status', 'items', 'total', 'tickets', 'reserved_until', 'checkout_url', 'event']
  def get_checkout_url(order)  # Only after confirming an order that costs money.
class MyOrderSerializer(ModelSerializer)  # For the account that owns the email of the order, so it may hold the code.
  event = PublicEventSerializer(read_only=True)
  ticket_count = SerializerMethodField()
  model = Order
  fields = ['code', 'status', 'ticket_count', 'event']
  def get_ticket_count(order)  # Valid tickets, or the number that was asked for if there are none yet.
class ConfirmOrderSerializer(Serializer)
  waitlist = BooleanField(default=False)

## backend/events/services.py
# Who may see an event, and what the organizer and helpers can do. Views only read the request and call these functions...
MAX_HELPERS = 20
MAX_TICKET_TYPES = 20
IMPORTANT_FIELDS = ('starts_at', 'ends_at', 'timezone', 'venue', 'city', 'online_url')
def events_managed_by(user)  # Events the user owns. The rule for everything except the door.
def events_helped_by(user)  # Events where the user's own, proven email was added as a helper.
def events_open_at_door_to(user)  # Owner or helper: may see the guest list and check guests in.
def events_in_search()  # Only what the organizer chose to show to everyone.
def _active_events(user)  # Drafts, and published events that have not ended.
def create_event(owner, **data)  [raises EventLimitError; calls lock_event_limit, count_new_event]
def update_event(event, **data)  [raises EventError; calls orders.send_all, lock_event, orders.tidy, queue_task, check_price, places_taken]
def save_ticket_type(event, ticket_type=None, **data)  # Create a ticket type, or change one. Old orders keep their price.  [raises EventError; calls orders.send_all, lock_event, check_price, orders.tidy, places_taken]
def delete_ticket_type(ticket_type)  [raises EventError; calls lock_event]
def publish(event)  [raises EventError; calls lock_event]
def cancel_event(event)  # Close the event, tell everyone and give all money back.  [raises EventError; calls lock_event, queue_task]
def delete_event(event)  [raises EventError; calls lock_event, uncount_event]
def add_helper(event, email)  # Says nothing about whether an account with this email exists.  [raises EventError; calls lock_event]
def forget_owner(user)  # Used when an account is deleted. Call inside a transaction.  [raises EventError]
def check_in(event, *, ticket_code=None, guest_id=None)  # By QR code, or by guest ID for someone found by name on the list.  [raises InvalidTicketError, EventClosedError, AlreadyCheckedInError]

## backend/events/tasks.py
def _get(order_id, status=None)  # None if the order has moved on, so that no outdated email is sent.
def _send(order, template, subject, *, with_tickets=False)  [calls qr_png]
def send_confirm_email(order_id)
def send_offer_email(order_id)
def send_waitlist_email(order_id)
def send_tickets_email(order_id)
def send_reminder_email(order_id)
def send_change_email(order_id)
def send_cancellation_email(order_id)
def send_refund_email(order_id)  # For money that arrived when no place could be given.
def update_places()
def send_reminders()

## backend/events/tests.py
full flow; other users cannot touch the event; ticket only works at its own event; limit counts only active events; validation and protected fields; capacity and asking twice; old requests are deleted; cannot lower capacity below guests; guest cancels and joins again with new ticket; cancelling event tells guests and closes it; join can be retried when email queue is down; join is rate limited; cover image is checked; all emails; times are in the time zone of the event; every qr code is inside the email; group order with two types; one email can have ten tickets; types of other events and closed sales are refused; organizer edits types; only public published future events; search and filters; online link is only for ticket holders; shows only orders of my proven email; unconfirmed orders and unproven accounts; opening the page changes nothing but the button does; only the buttons are limited; page offers the waiting list when full; helper can check in but not manage; unverified or other event helper is refused; check in needs exactly one kind of id; guest search and export; reminder is sent once one day before; guests hear about important changes only; next in line gets the free place; unproven email is not on the list; more capacity helps the list and nobody can jump it; group that does not fit does not block others; tickets are sent later when the queue was down; last place is given once; using the link many times gives one ticket; event limit holds

## backend/events/tickets.py
def qr_png(ticket_code)  # The QR code of a ticket, as PNG bytes.

## backend/events/urls.py
  path('events/', views.EventListView.as_view(), name='list')
  path('events/<uuid:event_id>/', views.EventDetailView.as_view(), name='detail')
  path('events/<uuid:event_id>/publish/', views.EventActionView.as_view(service=services.publish), name='publish')
  path('events/<uuid:event_id>/cancel/', views.EventActionView.as_view(service=services.cancel_event), name='cancel')
  path('events/<uuid:event_id>/ticket-types/', views.TicketTypeListView.as_view(), name='ticket-types')
  path('events/<uuid:event_id>/ticket-types/<uuid:ticket_type_id>/', views.TicketTypeDetailView.as_view(), name='ticket-type')
  path('events/<uuid:event_id>/orders/', views.OrderListView.as_view(), name='orders')
  path('events/<uuid:event_id>/helpers/', views.HelperListView.as_view(), name='helpers')
  path('events/<uuid:event_id>/helpers/<uuid:helper_id>/', views.HelperDetailView.as_view(), name='helper')
  path('events/<uuid:event_id>/guests/export/', views.GuestExportView.as_view(), name='guests-export')
  path('events/helping/', views.HelpedEventsView.as_view(), name='helping')
  path('events/<uuid:event_id>/guests/', views.GuestListView.as_view(), name='guests')
  path('events/<uuid:event_id>/check-in/', views.CheckInView.as_view(), name='check-in')
  path('discover/', views.DiscoverView.as_view(), name='discover')
  path('e/<slug:slug>/', views.PublicEventView.as_view(), name='public')
  path('e/<slug:slug>/join/', views.JoinView.as_view(), name='join')
  path('e/<slug:slug>/waitlist/', views.JoinView.as_view(waitlist=True), name='waitlist')
  path('my/orders/', views.MyOrdersView.as_view(), name='my-orders')
  path('orders/<str:code>/', views.OrderView.as_view(), name='order')
  path('orders/<str:code>/confirm/', views.ConfirmOrderView.as_view(), name='confirm-order')
  path('orders/<str:code>/cancel/', views.CancelOrderView.as_view(), name='cancel-order')
  path('tickets/<str:ticket_code>/', views.TicketView.as_view(), name='ticket')
  path('tickets/<str:ticket_code>/cancel/', views.CancelTicketView.as_view(), name='cancel-ticket')

## backend/events/views.py
CANCELLED = 'Cancelled. If you paid, your money will be returned.'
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
class TicketTypeMixin(OrganizerMixin)
  serializer_class = TicketTypeSerializer
  lookup_url_kwarg = 'ticket_type_id'
  def get_queryset()
class TicketTypeListView(TicketTypeMixin, ListCreateAPIView)
  def perform_create(serializer)  [calls services.save_ticket_type]
class TicketTypeDetailView(TicketTypeMixin, RetrieveUpdateDestroyAPIView)
  def perform_update(serializer)  [calls services.save_ticket_type]
  def perform_destroy(ticket_type)  [calls services.delete_ticket_type]
class OrderListView(OrganizerMixin, ListAPIView)  # Who ordered, who still has to pay and who is waiting.
  serializer_class = OrganizerOrderSerializer
  pagination_class = Pagination
  def get_queryset()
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
class DiscoverView(ListAPIView)  # Public events that have not ended, soonest first.
  permission_classes = [AllowAny]
  serializer_class = FoundEventSerializer
  pagination_class = Pagination
  def option(name)
  def time(name)  [raises ValidationError]
  def get_queryset()  [calls services.events_in_search().annotate, services.events_in_search]
class PublicEventView(RetrieveAPIView)
  permission_classes = [AllowAny]
  serializer_class = PublicEventDetailSerializer
  queryset = Event.objects.exclude(status=Event.Status.DRAFT)
  lookup_field = 'slug'
class JoinView(GenericAPIView)
  permission_classes = [AllowAny]
  serializer_class = JoinSerializer
  queryset = PublicEventView.queryset
  lookup_field = 'slug'
  throttle_scope = 'join'
  waitlist = False
  def post(request, slug)  [calls orders.place_order]
class OrderView(GenericAPIView)  # For the guest who has the order code from the email.
  permission_classes = [AllowAny]
  serializer_class = OrderSerializer
  def get(request, code)  [calls orders.get_order]
class MyOrdersView(ListAPIView)  # Everything I ordered with the email of my account.
  permission_classes = [IsAuthenticated, IsVerifiedUser]
  serializer_class = MyOrderSerializer
  pagination_class = Pagination
  def get_queryset()  [calls orders.orders_of]
def confirm(code, waitlist)  # Returns the payment page if the order has to be paid, otherwise None.  [calls orders.confirm_order]
class ConfirmOrderView(GenericAPIView)  # Send the guest to `checkout_url` if there is one.
  permission_classes = [AllowAny]
  serializer_class = ConfirmOrderSerializer
  throttle_scope = 'join'
  def post(request, code)  [calls orders.get_order]
class CancelOrderView(GenericAPIView)
  permission_classes = [AllowAny]
  serializer_class = MessageSerializer
  def post(request, code)  [calls orders.cancel_order]
class OrderPageView(APIView)  # The page behind the link in the emails, until there is a frontend.
  authentication_classes = []
  permission_classes = [AllowAny]
  renderer_classes = [TemplateHTMLRenderer]
  throttle_scope = 'join'
  def get_throttles()
  def page(code, error=None)  [calls orders.get_order]
  def get(request, code)
  def post(request, code)  [calls orders.cancel_order]
class TicketView(RetrieveAPIView)
  permission_classes = [AllowAny]
  serializer_class = TicketSerializer
  queryset = Registration.objects.select_related('event', 'ticket_type')
  lookup_field = 'ticket_code'
class CancelTicketView(GenericAPIView)
  permission_classes = [AllowAny]
  serializer_class = MessageSerializer
  def post(request, ticket_code)  [calls orders.cancel_ticket]
