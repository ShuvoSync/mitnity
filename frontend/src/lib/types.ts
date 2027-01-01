// What the API sends. The source is the serializers.py files in backend/.

export type Page<T> = { count: number; next: string | null; previous: string | null; results: T[] };

export type Category =
  | "arts" | "business" | "community" | "education" | "family" | "food"
  | "health" | "music" | "religion" | "sports" | "tech" | "other";
export type EventStatus = "draft" | "published" | "cancelled";

/** What anyone with the link sees. */
export type PublicEvent = {
  title: string;
  slug: string;
  description: string;
  category: Category;
  format: "in_person" | "online";
  venue: string;
  city: string;
  cover_image: string | null;
  timezone: string;
  starts_at: string;
  ends_at: string;
  currency: string;
  status: EventStatus;
};
export type FoundEvent = PublicEvent & { from_price: string | null };
export type HelpedEvent = PublicEvent & { id: string };
export type PublicTicketType = {
  id: string;
  name: string;
  description: string;
  price: string;
  sales_start: string | null;
  sales_end: string | null;
  on_sale: boolean;
  sold_out: boolean;
};
export type EventDetail = PublicEvent & { visibility: "unlisted" | "public"; ticket_types: PublicTicketType[] };

/** What the organizer sees and edits. */
export type MyEvent = PublicEvent & {
  id: string;
  online_url: string;
  visibility: "unlisted" | "public";
  capacity: number | null;
  created_at: string;
};
export type TicketType = Omit<PublicTicketType, "sold_out"> & { places: number | null };
export type Guest = {
  id: string;
  name: string;
  email: string;
  ticket_type: string;
  status: "joined" | "cancelled";
  checked_in_at: string | null;
  created_at: string;
};
export type OrderStatus = "new" | "waiting" | "paying" | "confirmed" | "cancelled";
export type OrderItem = { ticket_type: string; quantity: number; unit_price: string };
export type OrganizerOrder = {
  id: string;
  name: string;
  email: string;
  status: OrderStatus;
  items: OrderItem[];
  total: string;
  reserved_until: string | null;
  created_at: string;
};
export type Helper = { id: string; email: string; created_at: string };
export type Sales = {
  currency: string;
  received_amount: string;
  refunded_amount: string;
  net_amount: string;
  tickets: { name: string; price: string; valid: number }[];
};

/** For the guest who holds the secret code. */
export type Order = {
  name: string;
  status: OrderStatus;
  items: OrderItem[];
  total: string;
  tickets: {
    ticket_code: string;
    ticket_type: string;
    status: "joined" | "cancelled";
    checked_in_at: string | null;
  }[];
  reserved_until: string | null;
  checkout_url: string | null;
  event: PublicEvent;
};
export type MyOrder = { code: string; status: OrderStatus; ticket_count: number; event: PublicEvent };
export type Ticket = {
  name: string;
  ticket_type: string;
  status: "joined" | "cancelled";
  checked_in_at: string | null;
  online_url: string;
  event: PublicEvent;
};

export type Preferences = Record<"email" | "sms" | "push", Record<string, boolean>>;
export type User = {
  id: string;
  email: string | null;
  phone: string | null;
  country: string;
  is_verified: boolean;
  full_name: string | null;
  profile: {
    first_name: string;
    last_name: string;
    profile_picture: string | null;
    notification_prefs: Preferences;
  } | null;
};
export type Quota = { standard_event_limit: number };
export type Sent = { verification_id: string; message?: string };
