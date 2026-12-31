from celery import shared_task


@shared_task(
    autoretry_for=(Exception,), retry_backoff=10, max_retries=3, ignore_result=True
)
def refund_payment(payment_id):
    from payments import services

    services.refund(payment_id)


# Started by the clock, see core/settings/schedule.py
@shared_task(ignore_result=True)
def retry_refunds():
    from payments import services

    services.retry_refunds()
