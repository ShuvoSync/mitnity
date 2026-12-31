import logging

logger = logging.getLogger(__name__)

# For every task that sends something: try again after 10, 20 and 40 seconds.
RETRY = {
    "autoretry_for": (Exception,),
    "retry_backoff": 10,
    "max_retries": 3,
    "ignore_result": True,
}


def queue_task(task, **kwargs):
    """Send work to Celery. Returns False if the queue is unreachable."""
    try:
        task.delay(**kwargs)
        return True
    except Exception:
        logger.exception("Could not queue %s", getattr(task, "name", task))
        return False
