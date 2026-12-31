from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

from events.models import Registration
from events.tickets import qr_png

RETRY = {
    "autoretry_for": (Exception,),
    "retry_backoff": 10,
    "max_retries": 3,
    "ignore_result": True,
}


def _email(registration, template, subject):
    context = {"registration": registration, "event": registration.event}
    message = EmailMultiAlternatives(
        subject=subject,
        body=render_to_string(f"events/{template}.txt", context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[registration.email],
    )
    message.attach_alternative(
        render_to_string(f"events/{template}.html", context), "text/html"
    )
    return message


# Tasks receive only an ID, so no personal data or ticket code sits in the queue.
@shared_task(**RETRY)
def send_ticket_email(registration_id):
    registration = Registration.objects.select_related("event").get(id=registration_id)
    if registration.status != Registration.Status.JOINED:
        return
    message = _email(registration, "ticket", f"Your ticket: {registration.event.title}")
    message.attach("ticket.png", qr_png(registration.ticket_code), "image/png")
    message.send()


@shared_task(**RETRY)
def send_cancellation_email(registration_id):
    registration = Registration.objects.select_related("event").get(id=registration_id)
    _email(registration, "cancelled", f"Cancelled: {registration.event.title}").send()
