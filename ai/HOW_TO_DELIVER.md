# For the AI: how to work on Mitnity and deliver an update

The owner uploads a repomix file: the maps in `ai/`, plus the full code of the
part being changed. The owner's own message always comes first; this file is
only the default way of working.

## Before writing code

1. Read `ai/README.md`, the maps and `ARCHITECTURE.md`. Follow their rules.
2. If you need the body of a file that is only in a map, ask for it by path.
   Never rewrite a file you have not seen in full.
3. If the upload says that empty lines were removed, ask for a new upload without that
   repomix option. Line numbers are fine: strip them, and never put them in the files.

## What to deliver

One zip with exactly this inside:

```
mitnity_update/
    apply_update.py  an exact copy of ai/apply_update.py
    README.md      steps for the owner
    update.json    {"needs": [...], "delete": [...]}
    files/         every new or changed file, complete, in the project's layout
```

- `needs`: paths that prove the previous update is installed. May be empty.
- `delete`: files that are no longer used, one path each, no folders. May be empty.
- `files/`: whole files, never parts. Never include `.env`, `__pycache__`,
  uploads or database files.
- Only one update at a time. If an earlier one was not installed yet, send one
  new zip that contains both.

The owner commits, extracts the zip next to `backend/` and runs
`python mitnity_update/apply_update.py`, which checks, deletes, copies and then
removes `mitnity_update`. **Always put the script in the zip**, copied from
`ai/apply_update.py`; do not write a different one. If that file is not in the
upload, ask for it.

`mitnity_update/README.md` must be thorough and have, in this order: what the update does,
files it deletes, commands to install, commands to test, how to undo, and any
new `.env` values. Say clearly if the database must be reset, and give a backup
command first. Put the commands to run after installing between `<!-- next -->` and
`<!-- /next -->`; the script prints them.

If you cannot make a zip, give each file complete in its own code block with its
path above it, then the list of files to delete.

## Before you send it

- Add or update tests, run them, and report the real result. Say what you could not test.
- If models changed, include the new migration. Never edit an old one.
- Add new packages to `backend/requirements.txt` or `frontend/package.json` (send the new
  `package-lock.json` too) and new settings to `.env.example`.
- For the website run `npm run check`, `npm test` and `npm run build` in `frontend/`.
- Run `python ai/build.py` and include the changed maps. If you cannot run it,
  tell the owner to run it after installing.
- Update "Project status" below and include this file.

## How to answer the owner

Use short, simple English. Lead with the result, then the commands to copy, then
anything that needs care. Explain technical words. Be honest about weak points.
Ask at most one question, at the end.

## Project status

Product: an event platform, starting with free events. Paid tickets and event
websites with custom domains come later. Website in `frontend/`, Android later.

Done (the first upload did not start; the update with item 4 fixed that):
1. Login, verification codes, password reset, email and phone change
2. Events: create, publish, join, QR ticket by email, guest list, check-in
3. Feature switches, error IDs, request limits, AI maps
4. Event day: helpers, guest search and CSV, reminders, change emails. Waiting
   list. Paid tickets through Stripe with refunds (switched off until keys are set)
5. Ticket types, several tickets in one order, confirming by email, categories and
   public search, delete account. The event limit counts active events
6. Live server with HTTPS and daily backups (`DEPLOY.md`), tests on GitHub
7. API under `/api/v1/`, cleanup of unused and duplicate code, first migrations of
   `accounts` and `verification`
8. The compose files work with Docker and Podman. The owner uses **Podman**, others use
   Docker. He wants only the two ways in `README.md` (plain Python, and compose): do not
   add another start script. He has `podman-docker`, so give everyone `docker compose ...`
   (with a space: `docker-compose` does not exist there)
9. Fixed the test run on GitHub: `celery[redis]` in `requirements.txt` (not plain `celery`)
   also installs `packaging`, which Celery needs to talk to Redis. Without it nothing
   could be queued, so no email was sent
10. Design guide in `design/`. The owner chose the "Glass tickets" look: dark glass first,
   light too, calm background
11. Website in `frontend/` (Next.js 16, TypeScript) for everything the API can do: home, search,
    event, order, tickets with QR, sign up, login, password reset, account, organizer pages, door
    with camera scanner. In both compose files. New API address `/my/orders/`. One domain for all
12. All 9 emails in the same look, from one frame (`email/base.html`), QR codes inside the
    email. Fixed: emails showed Dhaka time for events in other time zones

**Design is decided.** Before any page or screen, read `design/DESIGN.md` and use
`design/tokens.css` and `design/components.css`. Do not show new styles unless he asks.
He dislikes heavy poster lettering, crowded pages and very colourful backgrounds.

Next:
1. Android app with Expo, on the same `/api/v1/`. `/go/<code>/` stays for links in old emails
2. Payouts to organizers. All ticket money now goes to one Stripe account, the owner's
3. Event websites: templates, custom domains. Discount codes
4. Social login (parked, see the warning in its settings file), push

Tested with Podman 4.9 as root, using stand-in images. Not tested yet: the real images,
Podman without root, a passing run on GitHub itself, real email, real SMS and a
real Stripe account. The website was tested in Chromium against the real API, in containers made
with a stand-in Node image. Not tested: the new `Caddyfile`, Safari, Firefox, a real phone camera.
