from celery import shared_task

from core.queue import RETRY


@shared_task(**RETRY)
def send_refund(refund_id):
    from payments import services

    services.refund(refund_id)


# Started by the clock, see core/settings/schedule.py
@shared_task(ignore_result=True)
def retry_refunds():
    from payments import services

    services.retry_refunds()
