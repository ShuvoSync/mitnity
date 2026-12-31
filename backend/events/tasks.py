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


def _get(registration_id):
    return Registration.objects.select_related("event").get(id=registration_id)


def _send(registration, template, subject, *, with_qr=False):
    event = registration.event
    context = {
        "registration": registration,
        "event": event,
        "pay_link": f"{settings.PUBLIC_URL}/pay/{registration.ticket_code}/",
        "pay_before": event.in_local_time(registration.reserved_until),
    }
    message = EmailMultiAlternatives(
        subject=f"{subject}: {event.title}",
        body=render_to_string(f"events/{template}.txt", context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[registration.email],
    )
    message.attach_alternative(
        render_to_string(f"events/{template}.html", context), "text/html"
    )
    if with_qr:
        message.attach("ticket.png", qr_png(registration.ticket_code), "image/png")
    message.send()


# Tasks receive only an ID, so no personal data or ticket code sits in the queue.


@shared_task(**RETRY)
def send_ticket_email(registration_id):
    registration = _get(registration_id)
    if registration.status == Registration.Status.JOINED:
        _send(registration, "ticket", "Your ticket", with_qr=True)


@shared_task(**RETRY)
def send_payment_email(registration_id):
    registration = _get(registration_id)
    if registration.status == Registration.Status.PENDING:
        _send(registration, "payment", "Pay for your ticket")


@shared_task(**RETRY)
def send_waitlist_email(registration_id):
    registration = _get(registration_id)
    if registration.status == Registration.Status.WAITING:
        _send(registration, "waitlist", "You are on the waiting list")


@shared_task(**RETRY)
def send_reminder_email(registration_id):
    registration = _get(registration_id)
    if registration.status == Registration.Status.JOINED:
        _send(registration, "reminder", "Reminder", with_qr=True)


@shared_task(**RETRY)
def send_change_email(registration_id):
    registration = _get(registration_id)
    if registration.status == Registration.Status.JOINED:
        _send(registration, "changed", "New details")


@shared_task(**RETRY)
def send_cancellation_email(registration_id):
    _send(_get(registration_id), "cancelled", "Cancelled")


@shared_task(**RETRY)
def send_refund_email(registration_id):
    """For money that arrived when no place could be given."""
    _send(_get(registration_id), "refunded", "Your payment will be refunded")


# Started by the clock, see core/settings/schedule.py


@shared_task(ignore_result=True)
def update_places():
    from events import services

    services.update_places()


@shared_task(ignore_result=True)
def send_reminders():
    from events import services

    services.send_reminders()
