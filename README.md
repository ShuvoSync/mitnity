# Mitnity Project

## Project Overview
Mitnity is an event platform: a Django API in `backend/` and a website in `frontend/` (Next.js, TypeScript). This guide will help you set up and manage the project efficiently.

---

## 1. Local Development Setup (Without Docker)

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd Mitnity
   ```
2. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
3. **Install dependencies:**
   ```bash
   pip install -r backend/requirements.txt
   ```
4. **Configure environment variables:**
   - Copy `.env.example` to `.env` and fill in the required values.
5. **Apply migrations:**
   ```bash
   cd backend
   python manage.py migrate
   ```
6. **Create a superuser:**
   ```bash
   python manage.py createsuperuser
   ```
7. **Run the development server:**
   ```bash
   python manage.py runserver
   ```
8. **Run the website** in a second terminal (needs Node.js 22 or newer), then open http://localhost:3000:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   In `.env` set `ORDER_PAGE_URL=http://localhost:3000/orders`, so that links in emails open the website.

---

## 2. Docker Setup & Commands

### With Podman
Install these once. The `docker` command then runs Podman, and every command below works
as it is written:
```bash
sudo dnf install podman-docker podman-compose    # Fedora
sudo apt install podman-docker podman-compose    # Ubuntu, Debian
```

### Build and Start All Services
```bash
docker compose up --build
```
The first time, make the tables and your account (see "Run Django Management Commands"). Then open
http://localhost:3000. Emails are not really sent yet: read codes and links with
`docker compose logs -f celery_worker`.

### Start Services (if already built)
```bash
docker compose up
```

### Stop All Services
```bash
docker compose down
```

### View Logs
```bash
docker compose logs -f
```

### Run Django Management Commands (e.g., migrations)
```bash
docker compose exec backend python backend/manage.py makemigrations
docker compose exec backend python backend/manage.py migrate
docker compose exec backend python backend/manage.py createsuperuser
```

### Open a Shell in the Backend Container
```bash
docker compose exec backend bash
```

### Rebuild Backend Only
```bash
docker compose build backend
```

---

### Run the Tests
```bash
docker compose exec backend python backend/manage.py test accounts events payments core
```
Tests need `DJANGO_DEBUG=True`, Postgres and Redis.

The website has its own checks:
```bash
docker compose exec frontend npm run check
docker compose exec frontend npm test
```

---

## Auth API
**Every API address starts with `/api/v1`**, for example `/api/v1/login/`. An installed
Android app keeps working when a later version of the API is added next to it.

All requests are `POST` with JSON unless noted.

| Step | URL | Body |
|---|---|---|
| Register | `/register/` | `email` or `phone`, `password`, `re_password` |
| Verify account | `/auth/account-verify/` | `verification_id`, `code` |
| Log in | `/login/` | `email` or `phone`, `password` |
| Refresh login | `/token/refresh/` | `refresh` |
| Log out | `/logout/` | `refresh` |
| Forgot password | `/auth/reset-password/` | `email` or `phone` |
| Check reset code | `/auth/reset-password/verify/` | `verification_id`, `code` (returns `reset_token`) |
| Set new password | `/auth/reset-password/confirm/` | `reset_token`, `new_password`, `re_new_password` |
| Change password (`PUT`) | `/change-password/` | `old_password`, `new_password`, `re_new_password` |
| Change email | `/auth/email/change/` | `new_email` |
| Confirm new email | `/auth/email/change/verify/` | `verification_id`, `code` |
| Change phone | `/auth/phone/change/` | `new_phone` |
| Confirm new phone | `/auth/phone/change/verify/` | `verification_id`, `code` |
| Delete account | `/account/delete/` | `password` |

Add `resend/` to any verify URL to get a new code (send `verification_id`).

---

## Events API
These also start with `/api/v1`.

| Who | Step | Request |
|---|---|---|
| Organizer | List or create | `GET` / `POST /events/` |
| Organizer | View, edit, delete a draft | `GET` / `PATCH` / `DELETE /events/<id>/` |
| Organizer | Publish or cancel | `POST /events/<id>/publish/`, `POST /events/<id>/cancel/` |
| Organizer | List or add ticket types | `GET` / `POST /events/<id>/ticket-types/` with `name`, `price`, `places` |
| Organizer | Change or delete one | `PATCH` / `DELETE /events/<id>/ticket-types/<type_id>/` |
| Organizer | Orders, waiting list | `GET /events/<id>/orders/`, optional `?status=waiting` |
| Organizer | List or add helpers | `GET` / `POST /events/<id>/helpers/` with `email` |
| Organizer | Remove a helper | `DELETE /events/<id>/helpers/<helper_id>/` |
| Organizer | Guest list as CSV | `GET /events/<id>/guests/export/` |
| Organizer | Ticket sales | `GET /events/<id>/sales/` |
| Helper | Events I help at | `GET /events/helping/` |
| Organizer, helper | Guest list | `GET /events/<id>/guests/`, optional `?search=`, `?status=`, `?checked_in=true` |
| Organizer, helper | Check in a guest | `POST /events/<id>/check-in/` with `ticket_code` or `guest_id` |
| Guest | Find public events | `GET /discover/`, optional `?search=`, `?category=`, `?city=`, `?format=`, `?free=true`, `?starts_after=`, `?starts_before=` |
| Guest | Event page | `GET /e/<slug>/` |
| Guest | Order tickets | `POST /e/<slug>/join/` with `name`, `email`, `items` |
| Guest | Join the waiting list of a full event | `POST /e/<slug>/waitlist/`, same body |
| Guest with account | All orders made with my email | `GET /my/orders/` |
| Guest | See an order (code is in the email) | `GET /orders/<code>/` |
| Guest | Confirm it | `POST /orders/<code>/confirm/`. If the answer has a `checkout_url`, go there to pay |
| Guest | Cancel all of it | `POST /orders/<code>/cancel/` |
| Guest | See or cancel one ticket | `GET /tickets/<code>/`, `POST /tickets/<code>/cancel/` |

`items` looks like `[{"ticket_type": "<id>", "quantity": 2}]`. Leave it out if the
event has one ticket type. The link in the emails opens `ORDER_PAGE_URL`. If that is not set
(without containers), it is a simple page of the API at `/go/<code>/`.

To create an event, send `title`, `starts_at` and `ends_at`. Optional:
`description`, `venue`, `timezone`, `capacity`, `cover_image`, `currency`,
`category`, `city`, `format` (`in_person` or `online`), `online_url` (only ticket
holders see it) and `visibility` (`unlisted` or `public`; only public events are in
the search). A new event has one free ticket type called Regular.

A helper needs a verified account with the same email. Tell them yourself; no
email is sent.

### Turning on paid tickets
1. Create a Stripe account and copy the **test** secret key into `STRIPE_SECRET_KEY`.
2. In Stripe, add a webhook to `https://<your-api>/api/v1/payments/webhook/` for the event
   `checkout.session.completed`. Copy its signing secret into `STRIPE_WEBHOOK_SECRET`.
   On your own computer use `stripe listen --forward-to localhost:8000/api/v1/payments/webhook/`,
   which prints a secret.
3. Set `PUBLIC_URL` to the address of the API, set `FEATURE_PAYMENTS=True`, restart.
4. Set `currency` on an event and a `price` on its ticket type. Buy a ticket with card `4242 4242 4242 4242`, then cancel it and check the refund.
5. Only then use the live key and a live webhook.

How the code is organized: see `ARCHITECTURE.md`. The live server: see `DEPLOY.md`.

---

## 3. Accessing Services
- **Website:** http://localhost:3000/
- **Backend API:** http://localhost:8000/
- **pgAdmin:** http://localhost:5050/ (login with credentials from your `.env`)
- **Postgres DB:** localhost:5432 (credentials from `.env`)

---

## 4. Useful Tips
- Update your `.env` file for secrets and DB credentials.
- Static files can be collected with:
  ```bash
  docker compose exec backend python backend/manage.py collectstatic
  ```
- If you add new dependencies, rebuild the backend:
  ```bash
  docker compose build backend
  ```
- Changes in `frontend/src` show at once. After a change in `design/`, run
  `docker compose restart frontend`. After a change in `package.json`, run
  `docker compose up --build`.

---

## 5. Troubleshooting
- If you get database connection errors, ensure the DB service is healthy and `.env` is correct.
- For dependency issues, rebuild the backend container.
- For shell access, always use `docker compose exec backend bash`.

---

## 6. Requirements
- Docker with Compose, or Podman with `podman-docker` and `podman-compose`
- Python 3.13+ and Node.js 22+ (only for local development without containers)

---

Feel free to extend this README as your project grows!
