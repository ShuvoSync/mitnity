"""Gives every event a ticket type and every guest an order. Loses nothing."""

import secrets

from django.db import migrations

NEW_STATUS = {
    "joined": "confirmed",
    "pending": "paying",
    "waiting": "waiting",
    "cancelled": "cancelled",
}


def move(apps, schema_editor):
    Event = apps.get_model("events", "Event")
    TicketType = apps.get_model("events", "TicketType")
    Order = apps.get_model("events", "Order")
    OrderItem = apps.get_model("events", "OrderItem")

    for event in Event.objects.all().iterator():
        kind = TicketType.objects.create(event=event, name="Regular", price=event.price)
        for guest in event.registrations.all():
            joined = guest.status == "joined"
            order = Order.objects.create(
                event=event,
                code=secrets.token_urlsafe(24),
                name=guest.name,
                email=guest.email,
                status=NEW_STATUS[guest.status],
                requested_at=guest.created_at,
                waiting_since=guest.waiting_since,
                reserved_until=guest.reserved_until,
                confirmed_at=(guest.ticket_sent_at or guest.created_at) if joined else None,
                email_sent_at=guest.ticket_sent_at,
                reminder_sent_at=guest.reminder_sent_at,
            )
            Order.objects.filter(pk=order.pk).update(created_at=guest.created_at)
            OrderItem.objects.create(
                order=order, ticket_type=kind, quantity=1, unit_price=event.price
            )
            guest.order = order
            guest.ticket_type = kind
            guest.price = event.price if joined else 0
            guest.save(update_fields=["order", "ticket_type", "price"])


class Migration(migrations.Migration):
    dependencies = [("events", "0003_ticket_types_and_orders")]
    operations = [migrations.RunPython(move)]
