import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)

RETRY = {
    "autoretry_for": (Exception,),
    "retry_backoff": 10,
    "max_retries": 3,
    "ignore_result": True,
}


@shared_task(**RETRY)
def send_verification_email(to, code, purpose, minutes):
    context = {"code": code, "purpose": purpose, "minutes": minutes}
    send_mail(
        subject=f"Your Mitnity code for {purpose.lower()}",
        message=render_to_string("email/verification_code.txt", context),
        html_message=render_to_string("email/verification_code.html", context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[to],
    )


@shared_task(**RETRY)
def send_verification_sms(to, code, purpose, minutes):
    body = f"Your Mitnity code for {purpose.lower()} is {code}. It expires in {minutes} minutes."
    if not settings.TWILIO_ACCOUNT_SID:
        if not settings.DEBUG:
            raise RuntimeError("Twilio is not configured, so the SMS was not sent.")
        # Development only: print the message so the flow can be tested by hand.
        logger.warning("[DEV SMS] to %s: %s", to, body)
        return
    from twilio.rest import Client

    client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
    client.messages.create(to=to, from_=settings.TWILIO_PHONE_NUMBER, body=body)
