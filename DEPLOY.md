# Putting Mitnity on a live server

`docker-compose.yml` is for your own computer. `docker-compose.prod.yml` is for
the live server. It runs:

| Part | Job |
|---|---|
| `caddy` | The only part the internet can reach. Gets the HTTPS certificate by itself, sends pictures and styles |
| `frontend` | The website |
| `backend` | The API, with a real web server (gunicorn) and `DEBUG` off |
| `celery_worker` | Emails, SMS, refunds |
| `celery_beat` | Starts timed work: reminders, waiting list, late refunds |
| `db`, `redis` | Not reachable from outside |
| `backup` | Saves the database and pictures every day in `backups/` |

## You need

- A server with Ubuntu, 2 GB memory or more, and Docker with the Compose plugin,
  or Podman with `podman-docker` and `podman-compose`
- One domain or subdomain for everything, for example `example.com`, whose DNS
  A record points to the server. The website, `/api/`, `/admin/` and `/media/` share it
- Only ports 22, 80 and 443 open in the firewall
- All migrations in Git, including those of `accounts` and `verification`

## First time

1. Get the code on the server and make the settings file:

   ```bash
   git clone <your-repo-url> mitnity
   cd mitnity
   cp .env.example .env
   chmod 600 .env
   ```

2. Make a secret for each password. Run this once per value:

   ```bash
   openssl rand -hex 32
   ```

   Use only such letters and digits: signs like `@` or `/` break the Redis address.

3. Fill in `.env`:

   ```
   DOMAIN=example.com
   ALLOWED_HOSTS=example.com
   PUBLIC_URL=https://example.com
   DJANGO_SECRET_KEY=<secret 1>
   POSTGRES_PASSWORD=<secret 2>
   REDIS_PASSWORD=<secret 3>
   ORDER_PAGE_URL=https://example.com/orders
   CORS_ALLOWED_ORIGINS=
   CSRF_TRUSTED_ORIGINS=https://example.com

   EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
   EMAIL_HOST=...
   EMAIL_HOST_USER=...
   EMAIL_HOST_PASSWORD=...
   DEFAULT_FROM_EMAIL=noreply@example.com
   ```

   Without the email settings no guest gets a ticket. `DJANGO_DEBUG` is always off
   here, whatever `.env` says. **Never change `DJANGO_SECRET_KEY` later** without
   a reason: everybody has to log in again.

4. Start it and make your admin account:

   ```bash
   docker compose -f docker-compose.prod.yml up --build -d
   docker compose -f docker-compose.prod.yml ps
   docker compose -f docker-compose.prod.yml exec backend python backend/manage.py createsuperuser
   ```

5. Open `https://example.com/health/`. It must say `{"status": "ok"}`. Then open
   `https://example.com/`: that is the website.
6. Send yourself a real ticket for a test event.

## Only with Podman

The commands on this page stay the same. Do this once, as the user that runs Mitnity, so that it may open ports 80 and 443 and
starts again after the server restarts:

```bash
echo net.ipv4.ip_unprivileged_port_start=80 | sudo tee /etc/sysctl.d/50-web-ports.conf
sudo sysctl --system
sudo loginctl enable-linger $USER
systemctl --user enable --now podman-restart.service
```

## Installing a new version

```bash
docker compose -f docker-compose.prod.yml exec backup sh /backup.sh once
git pull
docker compose -f docker-compose.prod.yml up --build -d
```

Migrations run by themselves when `backend` starts. The site is away for a
short moment.

## Backups

They are kept for 14 days (`BACKUP_KEEP_DAYS`). **They are on the same server, so
copy `backups/` to another place every day**, otherwise you lose both together.
They contain personal data: keep them private.

Check once that a backup really works, for example on your own computer.
To put one back:

```bash
C="docker compose -f docker-compose.prod.yml"
$C stop backend celery_worker celery_beat
$C exec backup sh -c 'pg_restore --clean --if-exists --no-owner -d $PGDATABASE /backups/db_<date>.dump'
$C up -d
```

Pictures:

```bash
docker run --rm -v mitnity-prod_media:/media -v ./backups:/backups:z docker.io/library/debian \
    tar -xzf /backups/media_<date>.tar.gz -C /media
```

## If something is wrong

| You see | Look at |
|---|---|
| No HTTPS or no answer | `docker compose -f docker-compose.prod.yml logs caddy`. Is the DNS record right, and are 80 and 443 open? |
| `Bad Request (400)` | The domain is not in `ALLOWED_HOSTS` |
| `backend` is not healthy | `... logs backend` |
| The website says it cannot load | `... logs frontend` and `... logs backend`. `DOMAIN` must be in `ALLOWED_HOSTS` |
| No emails | `... logs celery_worker` |
| `BACKUP FAILED` | `... logs backup` |
