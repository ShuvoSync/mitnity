# For the AI: how to work on Mitnity and deliver an update

The owner uploads a repomix file: the maps in `ai/`, plus the full code of the
part being changed. The owner's own message always comes first; this file is
only the default way of working.

## Before writing code

1. Read `ai/README.md`, the maps and `ARCHITECTURE.md`. Follow their rules.
2. If you need the body of a file that is only in a map, ask for it by path.
   Never rewrite a file you have not seen in full.
3. If the upload says that empty lines were removed, ask for a new upload
   without that repomix option. Otherwise files you return lose their spacing.

## What to deliver

One zip with exactly this inside:

```
new_extracted_folder/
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

The owner extracts it next to `backend/` and runs `python ai/apply_update.py`,
which deletes, copies and then removes `new_extracted_folder`. Do not write a
new install script.

`new_extracted_folder/README.md` must have, in this order: what the update does,
files it deletes, commands to install, commands to test, how to undo, and any
new `.env` values. Say clearly if the database must be reset, and give a backup
command first.

If you cannot make a zip, give each file complete in its own code block with its
path above it, then the list of files to delete.

## Before you send it

- Add or update tests, run them, and report the real result. Say what you could not test.
- If models changed, include the new migration. Never edit an old one.
- Add new packages to `backend/requirements.txt` and new settings to `.env.example`.
- Run `python ai/build.py` and include the changed maps. If you cannot run it,
  tell the owner to run it after installing.
- Update "Project status" below and include this file.

## How to answer the owner

Use short, simple English. Lead with the result, then the commands to copy, then
anything that needs care. Explain technical words. Be honest about weak points.
Ask at most one question, at the end.

## Project status

Product: an event platform, starting with free events. Paid tickets and event
websites with custom domains come later.

Done:
1. Login, verification codes, password reset, email and phone change
2. Events: create, publish, join, QR ticket by email, guest list, check-in
3. Feature switches, error IDs, request limits, AI maps

Next:
1. Frontend: login, create event, event page, QR scanner (framework not chosen yet)
2. Paid tickets (first country and payment company not chosen yet)
3. Event websites: templates, RSVP, custom domains
4. Social login (parked, see the warning in its settings file), push, production setup

Not tested yet: Docker, real email and real SMS sending.
