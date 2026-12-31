from django.db import migrations


def remove(apps, schema_editor):
    """Guests who were waiting or had not paid now only have an order. They get
    a ticket when the order is confirmed."""
    Registration = apps.get_model("events", "Registration")
    Registration.objects.filter(status__in=["pending", "waiting"]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("events", "0004_move_guests_to_orders"),
        # Payments must have let go of these guests first.
        ("payments", "0004_remove_registration"),
    ]
    operations = [migrations.RunPython(remove)]
