# frontend: the website: pages, parts, login cookies, calls to the API

## frontend/src/app/account/page.tsx
address: /account
const metadata: Metadata = { title: "Account" };
function AccountPage()

## frontend/src/app/bff/[...path]/route.ts
address: /bff/[...path]
"Backend for the frontend": passes requests of our own pages to the API and adds the login from the cookies. /bff/events becomes /api/v1/events/.

## frontend/src/app/door/[id]/page.tsx
address: /door/[id]
const metadata: Metadata = { title: "Check in" };
function DoorPage({ params }: PageProps<"/door/[id]">)

## frontend/src/app/e/[slug]/page.tsx
address: /e/[slug]
function generateMetadata({ params }: PageProps<"/e/[slug]">): Promise<Metadata>
function EventPage({ params }: PageProps<"/e/[slug]">)

## frontend/src/app/error.tsx
function ErrorPage({ error, reset }: { error: Error & { digest?: string }; reset: () => void })  // Shown when a page could not be made, for example when the API is not running.

## frontend/src/app/forgot/page.tsx
address: /forgot
const metadata: Metadata = { title: "Forgot password" };
function ForgotPage()

## frontend/src/app/layout.tsx
const metadata: Metadata =
const viewport: Viewport = { themeColor: [{ color: "#0e0a1d" }] };
function Layout({ children }: { children: ReactNode })

## frontend/src/app/login/page.tsx
address: /login
const metadata: Metadata = { title: "Log in" };
function LoginPage({ searchParams }: PageProps<"/login">)

## frontend/src/app/media/[...path]/route.ts
address: /media/[...path]
Pictures that people uploaded. On the live server Caddy answers these itself.
function GET(_: Request, { params }: { params: Promise<{ path: string[] }> })

## frontend/src/app/my-tickets/page.tsx
address: /my-tickets
const metadata: Metadata = { title: "My tickets" };
function MyTicketsPage()

## frontend/src/app/not-found.tsx
function NotFound()

## frontend/src/app/orders/[code]/page.tsx
address: /orders/[code]
The page behind the link in the emails. Opening it changes nothing, because email programs open links by themselves. Only the buttons do.
const metadata: Metadata = { title: "Your order", robots: { index: false } };
function OrderPage({ params }: PageProps<"/orders/[code]">)

## frontend/src/app/organizer/[id]/edit/page.tsx
address: /organizer/[id]/edit
function EditPage()

## frontend/src/app/organizer/[id]/guests/page.tsx
address: /organizer/[id]/guests
function GuestsPage()

## frontend/src/app/organizer/[id]/helpers/page.tsx
address: /organizer/[id]/helpers
function HelpersPage()

## frontend/src/app/organizer/[id]/layout.tsx
const metadata: Metadata = { title: "My event" };
function EventLayout({ children, params }: LayoutProps<"/organizer/[id]">)

## frontend/src/app/organizer/[id]/orders/page.tsx
address: /organizer/[id]/orders
function OrdersPage()

## frontend/src/app/organizer/[id]/page.tsx
address: /organizer/[id]
function OverviewPage()

## frontend/src/app/organizer/[id]/sales/page.tsx
address: /organizer/[id]/sales
function SalesPage()

## frontend/src/app/organizer/[id]/tickets/page.tsx
address: /organizer/[id]/tickets
function TicketTypesPage()

## frontend/src/app/organizer/new/page.tsx
address: /organizer/new
const metadata: Metadata = { title: "Create event" };
function NewEventPage()

## frontend/src/app/organizer/page.tsx
address: /organizer
const metadata: Metadata = { title: "My events" };
function OrganizerPage()

## frontend/src/app/page.tsx
address: /
Home: search, this week, event types, coming up.
function HomePage()

## frontend/src/app/robots.ts
function robots(): MetadataRoute.Robots

## frontend/src/app/search/page.tsx
address: /search
const metadata: Metadata = { title: "Search events" };
function SearchPage({ searchParams }: PageProps<"/search">)

## frontend/src/app/signup/page.tsx
address: /signup
const metadata: Metadata = { title: "Sign up" };
function SignUpPage({ searchParams }: PageProps<"/signup">)

## frontend/src/app/tickets/[code]/page.tsx
address: /tickets/[code]
const metadata: Metadata = { title: "Your ticket", robots: { index: false } };
function TicketPage({ params }: PageProps<"/tickets/[code]">)

## frontend/src/features/account/Account.tsx
function Account()
  calls: logout, user-details

## frontend/src/features/account/ChangeContact.tsx
function ChangeContact({ kind, current, onSaved }: Props)  // The change only happens after the code that we send to the new address.
  calls: auth/${kind}/change

## frontend/src/features/account/ChangePassword.tsx
function ChangePassword()
  calls: change-password

## frontend/src/features/account/CodeForm.tsx
function CodeForm({ path, id, sentTo, button, onDone }: Props)  // The six numbers from the email or SMS. Every flow with a code uses this.
  calls: ${path}/resend

## frontend/src/features/account/DeleteAccount.tsx
function DeleteAccount()
  calls: account/delete

## frontend/src/features/account/ForgotPassword.tsx
function ForgotPassword()  // Three steps: who, the code, the new password.
  calls: auth/reset-password, auth/reset-password/confirm

## frontend/src/features/account/Login.tsx
const enter = (next: string) => window.location.assign(next);  // A full page load, so that the top bar also knows about the login.
function Login({ next }: { next: string })
  calls: login

## frontend/src/features/account/NewPassword.tsx
function NewPassword({ names: [password, again], fields }: Props)  // Two password fields with the rules of the API (accounts/utils/validators.py).

## frontend/src/features/account/Notifications.tsx
function Notifications({ saved }: { saved: Preferences })  // Each switch saves by itself.
  calls: profile

## frontend/src/features/account/Profile.tsx
function Profile({ user, onSaved }: { user: User; onSaved: () => void })
  calls: profile, user-details

## frontend/src/features/account/SignUp.tsx
function SignUp({ next }: { next: string })
  calls: register

## frontend/src/features/door/Door.tsx
function Door({ eventId }: { eventId: string })  // For the organizer and the helpers: scan a ticket, or find the guest by name.
  calls: events/${encodeURIComponent(eventId)}/guests?status=joined&checked_in=true, events/${eventId}/check-in

## frontend/src/features/door/GuestList.tsx
function GuestList({ eventId, canCheckIn = false, canDownload = false, timezone, onCheckIn }: Props)  // One row for each ticket, with search.
  calls: ${path}/check-in, ${path}/guests?${new URLSearchParams({ search, page: String(page) })}

## frontend/src/features/door/Scanner.tsx
function Scanner({ onCode }: { onCode: (code: string) => void })  // Reads QR codes with the camera. The pictures never leave the phone.

## frontend/src/features/events/Filters.tsx
function Filters({ query }: { query: Record<string, string> })  // Every filter is in the address, so a search can be shared and the back button works.

## frontend/src/features/events/GetTickets.tsx
function GetTickets({ event, open, loggedIn }: Props)  // Choose tickets, then name and email. The tickets come after the link in the email.
  calls: e/${event.slug}/${asWaiting ? 

## frontend/src/features/home/Home.tsx
function Home({ bar, menu, days, dots, counts, coming }: Props)

## frontend/src/features/home/TypeTickets.tsx
type TypeCount = { category: Category; count: number | null };
function TypeTickets({ types, chosen, onChoose }: Props)  // The tall tickets. To animate them later: move the picture, not the card.

## frontend/src/features/home/Week.tsx
function Week({ days, dots, chosen, onChoose }: Props)  // The next seven days. One dot for each event, at most three.

## frontend/src/features/orders/EventFacts.tsx
function EventFacts({ event }: { event: PublicEvent })  // When and where.

## frontend/src/features/orders/MyTickets.tsx
function MyTickets()
  calls: my/orders?page=${page}

## frontend/src/features/orders/OrderTickets.tsx
function OrderTickets({ order, onChange }: { order: Order; onChange: () => void })  // One card with a QR code for each person.
  calls: tickets/${asking}/cancel

## frontend/src/features/orders/OrderView.tsx
function OrderView({ code }: { code: string })
  calls: ${path}/cancel, ${path}/confirm

## frontend/src/features/orders/TicketView.tsx
function TicketView({ code }: { code: string })  // One ticket: for the person at the door, or to send to a friend.
  calls: tickets/${encodeURIComponent(code)}

## frontend/src/features/organizer/EditEvent.tsx
function EditEvent()

## frontend/src/features/organizer/EventForm.tsx
function EventForm({ event, onSaved }: { event?: MyEvent; onSaved?: (event: MyEvent) => void })  // For a new event and for changing one.
  calls: events/${result.id}

## frontend/src/features/organizer/EventFrame.tsx
function useMyEvent(): Shared  // The event of this page. Loaded once for all pages in the menu.
function EventFrame({ id, children }: { id: string; children: ReactNode })  // Menu on the left, content on the right.
  calls: events/${encodeURIComponent(id)}

## frontend/src/features/organizer/Guests.tsx
function Guests()

## frontend/src/features/organizer/Helpers.tsx
function Helpers()  // People who may check guests in. They cannot change the event.
  calls: ${path}/${helper.id}

## frontend/src/features/organizer/MyEvents.tsx
const hasEnded = (event: PublicEvent) => Date.parse(event.ends_at) < Date.now();
function StatusLabel({ event }: { event: PublicEvent })
function MyEvents()
  calls: event-quota, events/helping, events?page=${page}

## frontend/src/features/organizer/Orders.tsx
function Orders()  // Who ordered, who still has to pay and who is waiting.
function Pages({ page, next, onChange }: { page: number; next: string | null; onChange: (page: number) => void })
  calls: events/${event.id}/orders?page=${page}${state ? 

## frontend/src/features/organizer/Overview.tsx
function Overview()  // Numbers first, then what you can do now.
  calls: ${path}/cancel, ${path}/publish

## frontend/src/features/organizer/SalesReport.tsx
function SalesReport()
  calls: events/${event.id}/sales

## frontend/src/features/organizer/TicketTypes.tsx
function TicketTypes()  // For example Regular, VIP or Early bird.
  calls: ${path}/${kind.id}

## frontend/src/lib/api.ts
How pages in the browser talk to the API: always through /bff, which adds the login (see src/app/bff). The browser itself never sees a login token.
function api<T>(path: string, { method = "GET", body }: Options = {}): Promise<T>
function goToLogin()
function useApi<T>(path: string | null)  // Loads something when the page opens. Pass null to load nothing yet.
function useAction()  // For buttons and forms: runs one action at a time and keeps its error.

## frontend/src/lib/categories.ts
const CATEGORIES: Record<Category, Look> =
const HOME_TYPES: Category[] = ["music", "food", "sports", "family"];  // The big cards on the home page.
const look = (category: string): Look => CATEGORIES[category as Category] ?? CATEGORIES.other;

## frontend/src/lib/dates.ts
Times are always shown in the time zone of the event, never of the reader. The words are put together here, because browsers and servers do not all write dates in exactly the same way.
function dayKey(time: string | Date, zone: string): string  // 2027-01-16
function clock(time: string | Date, zone: string): string  // 8:00 pm
function longDay(time: string | Date, zone: string): string  // Friday 15 January 2027
function shortTime(time: string | Date, zone: string): string  // 15 Jan, 8:00 pm
function stub(time: string | Date, zone: string)  // For the stub of a ticket.
function eventTime(event: { starts_at: string; ends_at: string; timezone: string })  // Two lines: the day, and from when to when.
const zoneName = (zone: string) => (zone.split("/").pop() ?? zone).replaceAll("_", " ");  // Asia/Dubai -> Dubai
function toLocalInput(time: string | Date, zone: string): string  // 2027-01-16T20:00, which is what <input type="datetime-local"> needs.
function fromLocalInput(local: string, zone: string): string  // The other way round: what someone typed, in the time zone of the event.
function weekFrom(now: Date, zone: string)  // Seven days from today: key, short names, and the exact moments they start and end.
type Day = ReturnType<typeof weekFrom>[number];

## frontend/src/lib/errors.ts
Turns every kind of error answer of the API into words for the person.
class ApiError extends Error
function readError(status: number, body: unknown, retryAfter?: string | null): ApiError
const NO_CONNECTION = "We cannot reach Mitnity. Check your internet and try again.";
function messageOf(error: unknown): string

## frontend/src/lib/links.ts
function safeNext(next: string | null | undefined): string  // Only an address on this site, so that a link cannot send people elsewhere after login.
function mediaPath(address: string | null): string | null  // Uploaded pictures are shown from this site: http://x/media/a.png -> /media/a.png
const webLink = (address: string | null | undefined)  // A link that someone typed. Anything but a web address is not shown as a link.
const contact = (text: string)  // People type an email or a phone in one field; the API wants to know which.

## frontend/src/lib/money.ts
function price(amount: string | number | null, currency: string): string  // AED 80, or AED 80.50. Nothing to pay is "Free".
function money(amount: string | number | null, currency: string): string

## frontend/src/lib/types.ts
What the API sends. The source is the serializers.py files in backend/.
type Page<T> = { count: number; next: string | null; previous: string | null; results: T[] };
type Category =
type EventStatus = "draft" | "published" | "cancelled";
type PublicEvent =  // What anyone with the link sees.
type FoundEvent = PublicEvent & { from_price: string | null };
type HelpedEvent = PublicEvent & { id: string };
type PublicTicketType =
type EventDetail = PublicEvent & { visibility: "unlisted" | "public"; ticket_types: PublicTicketType[] };
type MyEvent = PublicEvent &  // What the organizer sees and edits.
type TicketType = Omit<PublicTicketType, "sold_out"> & { places: number | null };
type Guest =
type OrderStatus = "new" | "waiting" | "paying" | "confirmed" | "cancelled";
type OrderItem = { ticket_type: string; quantity: number; unit_price: string };
type OrganizerOrder =
type Helper = { id: string; email: string; created_at: string };
type Sales =
type Order =  // For the guest who holds the secret code.
type MyOrder = { code: string; status: OrderStatus; ticket_count: number; event: PublicEvent };
type Ticket =
type Preferences = Record<"email" | "sms" | "push", Record<string, boolean>>;
type User =
type Quota = { standard_event_limit: number };
type Sent = { verification_id: string; message?: string };

## frontend/src/parts/BottomMenu.tsx
function BottomMenu()  // Phones only.

## frontend/src/parts/CopyLink.tsx
function CopyLink({ path }: { path: string })

## frontend/src/parts/Dialog.tsx
function Dialog({ title, open, onClose, children }: Props)  // The browser's own dialog: it keeps the keyboard inside, and Escape closes it.
function Ask({ text, keep, action, busy, error, onYes, ...dialog }: AskProps)  // "Are you sure?" The only place for the red button.

## frontend/src/parts/EventTicket.tsx
function EventTicket({ event, href, stubText, label, off = false }: Props)  // The wide ticket. Use it for every list of events.
function placeOf(event: Pick<PublicEvent, "format" | "venue" | "city">)

## frontend/src/parts/Field.tsx
function Field({ label, help, error, className = "", ...input }: Base & ComponentProps<"input">)  // Name above, field, help or error under it.
function TextArea({ label, help, error, ...input }: Base & ComponentProps<"textarea">)
function Select({ label, help, error, options, ...input }: Base & ComponentProps<"select"> & { options: [value: string, name: string][] })

## frontend/src/parts/Icon.tsx
type IconName = keyof typeof icons;
function Icon({ name, className = "" }: { name: IconName; className?: string })  // A line icon from design/icons. Always next to words, or in a button with a name.

## frontend/src/parts/Messages.tsx
function Note({ kind, children }: { kind?: Kind; children: ReactNode })  // A message in the page, above the thing it is about.
function Label({ kind, children }: { kind?: Kind; children: ReactNode })  // A short word about the state of something. Always words, never only a colour.
function Empty({ picture = "ticket", title, text, children }: { picture?: string; title: string; text: string; children?: ReactNode })  // Nothing here. Say what is missing, and give one thing to do.
const Loading = ({ what = "Loading" }: { what?: string })
function LoadState({ error, reload }: { error: string | null; reload: () => void })  // Loading, or what went wrong with a way to try again.

## frontend/src/parts/Page.tsx
The frame of every page: top bar, content, and the bottom menu on phones.
function currentTheme(): Promise<Theme>
function isLoggedIn()  // Only for what the page looks like. The API checks every request by itself.
function TopBar({ search = "", home = false }: { search?: string; home?: boolean })
function Page({ children, search, bottom = <BottomMenu />, form = false }: Props)

## frontend/src/parts/PhotoField.tsx
function PhotoField({ name, label, current, round = false, error }: Props)  // Choose a picture and see it before saving.

## frontend/src/parts/Picture.tsx
function Picture({ name, className = "", lazy = false }: { name: string; className?: string; lazy?: boolean })  // A 3D picture from design/pictures. Not for anything smaller than 80px.

## frontend/src/parts/QrCode.tsx
function QrCode({ text, label }: { text: string; label: string })  // Black on white in both themes, or phones cannot read it.

## frontend/src/parts/SearchBar.tsx
function SearchBar({ big = false, className = "", value = "" }: { big?: boolean; className?: string; value?: string })  // A normal form, so it also works before the page is fully loaded.

## frontend/src/parts/ThemeButton.tsx
type Theme = "dark" | "light";
function ThemeButton({ theme }: { theme: Theme })  // Remembers the choice in a cookie, so the server already sends the right theme.

## frontend/src/parts/TicketCount.tsx
function TicketCount({ name, value, max, onChange }: Props)  // Minus, number, plus.

## frontend/src/proxy.ts
Runs before every page. It allows only our own scripts, and sends people who are not logged in to the login page. Real checks are in the API: this is only for comfort.
function proxy(request: NextRequest)
const config =

## frontend/src/server/backend.ts
The only file that calls the Django API. In containers API_URL is the name of the backend container, so these calls never leave the computer.
const visitorOf = (headers: Headers)  // The address of the visitor, as told by Caddy. Django counts requests per visitor.
function callBackend

## frontend/src/server/public.ts
What pages load on the server: only things that everyone may see.
function discover(query: Record<string, string>, { share = false } = {})  // null if the API does not answer. Shared results are up to 30 seconds old.
const getEvent = cache(async (slug: string)  // null if there is no such event. Throws if the API does not answer.

## frontend/src/server/session.ts
The login of a person: two cookies that scripts in the page cannot read. access    proves who you are, works for 30 minutes refresh   gets a new pair, works for 7 days and only once
const ACCESS = "mitnity_access";
const REFRESH = "mitnity_refresh";
type Tokens = { access: string; refresh: string };
function expiry(token: string): number  // When a token stops working, in seconds. 0 if it cannot be read.
function refresh(token: string): Promise<Refreshed>
function saveLogin(request: NextRequest, response: NextResponse, tokens: Tokens)
function forgetLogin(response: NextResponse)
