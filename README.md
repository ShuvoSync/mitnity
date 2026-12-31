# Mitnity Project

## Project Overview
Mitnity is a Django-based backend project with Dockerized services for backend, PostgreSQL, and pgAdmin. This guide will help you set up and manage the project efficiently.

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

---

## 2. Docker Setup & Commands

### Build and Start All Services
```bash
docker-compose up --build
```

### Start Services (if already built)
```bash
docker-compose up
```

### Stop All Services
```bash
docker-compose down
```

### View Logs
```bash
docker-compose logs -f
```

### Run Django Management Commands (e.g., migrations)
```bash
docker-compose exec backend python backend/manage.py makemigrations
docker-compose exec backend python backend/manage.py migrate
docker-compose exec backend python backend/manage.py createsuperuser
```

### Open a Shell in the Backend Container
```bash
docker-compose exec backend bash
```

### Rebuild Backend Only
```bash
docker-compose build backend
```

---

### Run the Tests
```bash
docker-compose exec backend python backend/manage.py test accounts events payments core
```
Tests need `DJANGO_DEBUG=True`, Postgres and Redis.

---

## Auth API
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

Add `resend/` to any verify URL to get a new code (send `verification_id`).

---

## Events API

| Who | Step | Request |
|---|---|---|
| Organizer | List or create | `GET` / `POST /events/` |
| Organizer | View, edit, delete a draft | `GET` / `PATCH` / `DELETE /events/<id>/` |
| Organizer | Publish or cancel | `POST /events/<id>/publish/`, `POST /events/<id>/cancel/` |
| Organizer | List or add helpers | `GET` / `POST /events/<id>/helpers/` with `email` |
| Organizer | Remove a helper | `DELETE /events/<id>/helpers/<helper_id>/` |
| Organizer | Guest list as CSV | `GET /events/<id>/guests/export/` |
| Organizer | Ticket sales | `GET /events/<id>/sales/` |
| Helper | Events I help at | `GET /events/helping/` |
| Organizer, helper | Guest list | `GET /events/<id>/guests/`, optional `?search=`, `?status=`, `?checked_in=true` |
| Organizer, helper | Check in a guest | `POST /events/<id>/check-in/` with `ticket_code` or `guest_id` |
| Guest | Event page | `GET /e/<slug>/` |
| Guest | Join | `POST /e/<slug>/join/` with `name`, `email` |
| Guest | Join the waiting list of a full event | `POST /e/<slug>/waitlist/` with `name`, `email` |
| Guest | Pay (link in the email) | `GET /pay/<code>/` |
| Guest | View or cancel a ticket | `GET /tickets/<code>/`, `POST /tickets/<code>/cancel/` |

To create an event, send `title`, `starts_at` and `ends_at`. Optional:
`description`, `venue`, `timezone`, `capacity`, `cover_image`, `price`, `currency`.

A helper needs a verified account with the same email. Tell them yourself; no
email is sent.

### Turning on paid tickets
1. Create a Stripe account and copy the **test** secret key into `STRIPE_SECRET_KEY`.
2. In Stripe, add a webhook to `https://<your-api>/payments/webhook/` for the event
   `checkout.session.completed`. Copy its signing secret into `STRIPE_WEBHOOK_SECRET`.
   On your own computer use `stripe listen --forward-to localhost:8000/payments/webhook/`,
   which prints a secret.
3. Set `PUBLIC_URL` to the address of the API, set `FEATURE_PAYMENTS=True`, restart.
4. Buy a ticket with card `4242 4242 4242 4242`, then cancel it and check the refund.
5. Only then use the live key and a live webhook.

How the code is organized: see `ARCHITECTURE.md`.

---

## 3. Accessing Services
- **Backend API:** http://localhost:8000/
- **pgAdmin:** http://localhost:5050/ (login with credentials from your `.env`)
- **Postgres DB:** localhost:5432 (credentials from `.env`)

---

## 4. Useful Tips
- Update your `.env` file for secrets and DB credentials.
- Static files can be collected with:
  ```bash
  docker-compose exec backend python backend/manage.py collectstatic
  ```
- If you add new dependencies, rebuild the backend:
  ```bash
  docker-compose build backend
  ```

---

## 5. Troubleshooting
- If you get database connection errors, ensure the DB service is healthy and `.env` is correct.
- For dependency issues, rebuild the backend container.
- For shell access, always use `docker-compose exec backend bash`.

---

## 6. Requirements
- Docker & Docker Compose
- Python 3.13+ (for local development)

---

Feel free to extend this README as your project grows!
