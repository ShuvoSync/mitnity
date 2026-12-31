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
| `models.py` | Tables |
| `tasks.py` | Slow work done in the background |
| `stripe_api.py` | Only in `payments`: the one file that talks to Stripe |
| `exceptions.py` | Errors the user may see |
| `tests.py` | Proof that it works |

A request always goes: `urls -> views -> serializers -> services -> models`.

When one app needs another to do something, it calls that app's `services.py`
and does not change its tables. Example: `events` calls
`accounts.services.use_event_slot()`.

## Timed work

`core/settings/schedule.py` lists what runs by the clock. The `celery_beat`
container starts it and `celery_worker` does it. **Both must run**, otherwise
there are no reminders and unpaid places are never freed.

## How a paid ticket works

1. The guest joins. A place is kept for 1 hour (`pending`) and a link is emailed.
2. `/pay/<code>/` sends the guest to Stripe's page. Card details never reach us.
3. Stripe calls `/payments/webhook/`. **Only this gives the ticket**, never the
   page the guest sees after paying.
4. If the place is gone by then, or the guest paid twice, the money goes back.
5. Cancelling a ticket before the event starts, or the whole event, refunds in full.

## Finding an error

1. Every response has an `X-Request-ID` header. A 500 error also shows it as `request_id`.
2. Search the log for it: `docker-compose logs backend | grep <request_id>`
3. The log line names the module, for example `[events.views]`, and shows the exact line.
4. Background work (emails, SMS) is in `docker-compose logs celery_worker`.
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
- Lock the event first (`lock_event`), before guest or payment rows.
- Never give a ticket or change a payment without a signed Stripe message.
- List fields one by one in serializers. Never use `fields = "__all__"`.
- Give login, code and join views a `throttle_scope`.
- Never log codes, passwords or tokens.
- Keep secrets in `.env` only.
- Once a month run `pip install pip-audit && pip-audit -r backend/requirements.txt`.

## Parked

Social login is in `accounts/adapters.py`, `accounts/views/social_auth.py` and
`core/settings/parked_social_login.py`. Nothing loads these files. Read the
warning in the settings file before finishing it.
