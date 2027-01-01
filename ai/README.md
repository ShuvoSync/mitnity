# Mitnity code maps

For the AI: this folder is a short map of the whole backend and website, made from the code
by `ai/build.py`. It shows the classes, fields, functions, URLs and errors,
but not function bodies, and it leaves out admin, app config and parked files. Files given in full elsewhere in the upload are the
truth. If you must change or rely on the body of a file that is only in the map,
ask for that file instead of guessing. Never edit these maps by hand.

Django 5.2 REST API, JWT login, Postgres, Redis, Celery. Flow of a request:
urls -> views -> serializers -> services (all rules) -> models. Apps call each
other through `services.py`. Errors are DRF exceptions with a `code`. Views need
login unless they say AllowAny. Features are switched in `core/settings/features.py`.
More detail and the security rules: `ARCHITECTURE.md`.

**If you are asked to change code, read `ai/HOW_TO_DELIVER.md` first.** It says how
to send the update and what is done so far.

**If you are asked to make or change a page, read `design/DESIGN.md` too.** It holds the
colours, spacing and parts every page must use.

<!-- maps -->
- `ai/accounts.md`: users, profiles, passwords, event limits
- `ai/communication.md`: sending verification email and SMS
- `ai/core.md`: settings, feature switches, errors, uploads, queue, health
- `ai/events.md`: events, search, ticket types, orders, tickets, waiting list, check-in
- `ai/payments.md`: paid tickets through Stripe, refunds, sales
- `ai/verification.md`: codes sent by email and SMS
- `ai/frontend.md`: the website: pages, parts, login cookies, calls to the API
<!-- /maps -->

## Making an upload

Run these from the main folder. First refresh the maps, then pack the maps plus
only the app you are working on.

```bash
python ai/build.py
npx repomix --include "ai/*.md,ARCHITECTURE.md,backend/events/**" --ignore "**/migrations/**" -o upload.xml
```

Change `backend/events/**` for the job:

| Job | Use in place of `backend/events/**` |
|---|---|
| Events, guests, tickets | `backend/events/**` |
| Login, profile, passwords | `backend/accounts/**,backend/verification/**` |
| Email and SMS codes | `backend/verification/**,backend/communication/**` |
| Settings, errors, security | `backend/core/**` |
| Payments | `backend/payments/**,backend/events/**` |
| A page of the website | `design/DESIGN.md,frontend/src/parts/**,frontend/src/lib/**,frontend/src/features/<name>/**` |
| Login of the website | `frontend/src/server/**,frontend/src/app/bff/**,frontend/src/proxy.ts,frontend/src/lib/**` |
| Design | `design/*.md,design/*.css,design/home.html` |
| Docker and packages | `docker/**,docker-compose*.yml,DEPLOY.md,frontend/package.json,frontend/next.config.ts,backend/requirements.txt,backend/core/settings/**` |
| Planning or questions only | leave it out |

Check `upload.xml` before sharing it. It must never contain your `.env` file.
