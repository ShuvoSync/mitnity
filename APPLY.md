# How to apply the auth fix

Do this on a new git branch so you can go back:

1. `git checkout -b fix-auth`
2. From the project's main folder, delete the old files:

```bash
rm -rf backend/accounts/migrations backend/verification/migrations
rm -f \
backend/accounts/serializers/email_phone.py \
backend/accounts/serializers/verification.py \
backend/accounts/services/verification.py \
backend/accounts/signals.py \
backend/accounts/utils/tasks.py \
backend/accounts/utils/verification.py \
backend/accounts/views.py \
backend/accounts/views/verification.py \
backend/communication/email/__init__.py \
backend/communication/email/email_utils.py \
backend/communication/email/handlers.py \
backend/communication/email/tasks.py \
backend/communication/email/templates/__init__.py \
backend/communication/email/templates/email/verification_code.html \
backend/communication/email/templates/email/verification_code.txt \
backend/communication/notifier.py \
backend/communication/sms/__init__.py \
backend/communication/sms/handlers.py \
backend/communication/sms/sms_templates.py \
backend/communication/sms/sms_utils.py \
backend/communication/sms/tasks.py \
backend/verification/handlers.py \
backend/verification/signals.py \
backend/verification/utils/__init__.py \
backend/verification/utils/code_manager.py \
backend/verification/utils/exceptions.py \
backend/verification/utils/limiter.py \
backend/verification/utils/security.py \
backend/verification/utils/verification_manager.py
```

3. Copy everything in this zip over your project and allow it to replace files.
4. Compare your `.env` with `.env.example`.
5. Reset the local database. The tables changed, so the old one will not work.
   **This deletes all local Mitnity database data, so back up anything you need first:**

```bash
docker-compose down
docker volume rm mitnity_postgres_data
docker-compose up --build -d
docker-compose exec backend python backend/manage.py migrate
docker-compose exec backend python backend/manage.py test accounts
```

6. Codes for email and SMS appear in the worker log while testing:
   `docker-compose logs -f celery_worker`

The new API is listed in README.md.
