# How Mitnity is organized

| App | Its one job |
|---|---|
| `core` | Settings, feature switches, errors, uploads, queue |
| `accounts` | Users, profiles, passwords, event limits |
| `verification` | Codes sent by email and SMS |
| `communication` | Sending verification email and SMS |
| `events` | Events, guests, tickets, waiting list, helpers, check-in |
| `payments` | Paid tickets through Stripe, refunds, sales. Off until you add Stripe keys |

## Inside an app

| File | Job |
|---|---|
| `urls.py` | Which address goes to which view |
| `views.py` | Reads the request, calls a service, returns the answer. No rules here |
| `serializers.py` | Checks input and chooses which fields are shown |
| `services.py` | **All rules and database changes** |
| `orders.py` | Only in `events`: the rules for places, orders, tickets and the waiting list |
| `models.py` | Tables |
| `tasks.py` | Slow work done in the background |
| `stripe_api.py` | Only in `payments`: the one file that talks to Stripe |
| `exceptions.py` | Errors the user may see |
| `tests.py` | Proof that it works |

A request always goes: `urls -> views -> serializers -> services -> models`.

When one app needs another to do something, it calls that app's `services.py`
and does not change its tables. Example: `events` calls
`accounts.services.lock_event_limit()`.

## The website (`frontend/`)

Next.js with TypeScript. One folder for each job, so an error is fast to find:

| Folder in `frontend/src` | Job |
|---|---|
| `app/` | One folder for each address. These files are short: they only choose what to show |
| `features/` | The real pages: `home`, `events`, `orders`, `account`, `organizer`, `door` |
| `parts/` | One component for each part of `design/DESIGN.md`. No rules of the product |
| `lib/` | Small helpers: dates, money, links, error words, types of the API |
| `server/` | Runs only on the server: calls the API, keeps the login |
| `proxy.ts` | Security header, and "log in first" |

```
browser -> /bff/events -> frontend/src/app/bff -> Django /api/v1/events/
```

- **The browser never sees a login token.** They are in cookies that scripts cannot read.
  `/bff` adds them to each request and renews them. It refuses requests from other websites.
- All rules stay in Django. The website only shows them, so the Android app gets the same rules.
- `server/session.ts` shares renewed logins in memory: run **one** frontend container.
- The design is copied from `design/`. Never edit `frontend/generated` or `frontend/public/pictures`.
- New page: a folder in `app/`, the content in `features/`, built from `parts/`.

## Timed work

`core/settings/schedule.py` lists what runs by the clock. The `celery_beat`
container starts it and `celery_worker` does it. **Both must run**, otherwise
there are no reminders and unpaid places are never freed.

## How an order works

```
NEW -> CONFIRMED                   free: the tickets exist now
NEW -> PAYING -> CONFIRMED         costs money
NEW -> WAITING -> (one of the two above, when places become free)
```

1. The guest fills in the form. An **order** is made and a link is emailed.
   **No place is taken yet**, because anyone can type any email address.
2. The guest opens the link and presses the button. Now places are taken. An order
   that costs money keeps them for 40 minutes and goes to Stripe's page.
   Card details never reach us.
3. Stripe calls `/api/v1/payments/webhook/`. **Only this gives paid tickets**, never the
   page the guest sees after paying.
4. If the places are gone by then, or the guest paid twice, the money goes back.
5. Every ticket has its own QR code and can be cancelled on its own. The price of
   that ticket is refunded until the event starts.

| Word in the code | Meaning |
|---|---|
| `TicketType` | Regular, VIP... with its price and number of places |
| `Order` | What one person asked for. Its secret `code` is only in the emails |
| `OrderItem` | "2 x VIP", with the price at that moment |
| `Registration` | One ticket for one person at the door |
| `Payment`, `Refund` | Money in, money back |

All of this is in `events/orders.py` and `payments/services.py`. What the
organizer does is in `events/services.py`.

## Website now, Android later

- Every API address starts with `/api/v1/`. Adding fields is always fine. Never remove or
  rename something in v1 that an installed app uses: add `/api/v2/` next to it.
- The API knows nothing about the website. Both apps use the same addresses and JWT login; the
  Android app calls `/api/v1/` directly.
- `/api/schema/` describes the whole API, so TypeScript types can be made from it.

## Finding an error

1. Every response has an `X-Request-ID` header. A 500 error also shows it as `request_id`.
2. Search the log for it: `docker compose logs backend | grep <request_id>`
3. The log line names the module, for example `[events.views]`, and shows the exact line.
4. Background work (emails, SMS) is in `docker compose logs celery_worker`.
5. Fix it, then run that app's tests: `python backend/manage.py test events`

An error with a `code`, such as `event_full`, is a rule and not a bug.
Search for the code in the app's `exceptions.py`.

## Adding a feature

1. Create an app with the files above.
2. Add it to `LOCAL_APPS` in `core/settings/base.py`.
3. Add a switch in `core/settings/features.py`, off by default.
4. Add its URLs to `FEATURE_URLS` in `core/urls.py`.
5. Write tests, then set `FEATURE_<NAME>=True` in `.env` and restart.

If a feature causes trouble when live, switch it off the same way.

## Security rules to keep

- Views need login by default. Public ones must say `AllowAny`.
- Get events only through `events_managed_by(user)`, or `events_open_at_door_to(user)`
  for the guest list and check-in. Never `Event.objects.get(id=...)`.
- Get public lists only through `events_in_search()`, so that unlisted events stay hidden.
- Never put an order code, a ticket code or `online_url` in an answer for someone else.
- Give a list of order codes only to the account whose proven email made them (`orders_of(user)`).
- In the website call the API only through `lib/api.ts` (browser) or `server/` (server). Never put a
  token in a page, and never use `dangerouslySetInnerHTML`.
- Lock the event first (`lock_event`), before guest or payment rows.
- Never give a ticket or change a payment without a signed Stripe message.
- List fields one by one in serializers. Never use `fields = "__all__"`.
- Give login, code and join views a `throttle_scope`.
- Never log codes, passwords or tokens.
- Keep secrets in `.env` only. The frontend container gets none of them.
- Once a month run `pip install pip-audit && pip-audit -r backend/requirements.txt`.

## Containers: keep both Docker and Podman working

- Write image names in full: `docker.io/library/postgres:...`.
- Add `:z` to folders of the project that a container uses.
- Do not use `condition: service_healthy`; Podman needs systemd for it. Use
  `backend/wait.py` in the command.
- Do not use the volume option `nocopy`. Write a command as a list if it holds `${NAME:?text}`.

## Tests and the live server

- `.github/workflows/tests.yml` runs all tests on GitHub after every push.
- `DEPLOY.md` explains the live server and the backups.
- `/health/` says whether the API, the database and Redis work.

## Parked

Social login is in `accounts/adapters.py`, `accounts/views/social_auth.py` and
`core/settings/parked_social_login.py`. Nothing loads these files. Read the
warning in the settings file before finishing it.
