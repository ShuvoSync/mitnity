from django.db import migrations


def move(apps, schema_editor):
    Payment = apps.get_model("payments", "Payment")
    Refund = apps.get_model("payments", "Refund")
    for payment in Payment.objects.select_related("registration").iterator():
        payment.order_id = payment.registration.order_id
        if payment.status in ("refunding", "refunded"):
            done = payment.status == "refunded"
            Refund.objects.create(
                payment=payment,
                amount=payment.amount,
                status="done" if done else "pending",
                done_at=payment.refunded_at,
            )
            payment.status = "paid"
        payment.save()


class Migration(migrations.Migration):
    dependencies = [("payments", "0002_orders_and_refunds")]
    operations = [migrations.RunPython(move)]
