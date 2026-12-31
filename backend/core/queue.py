import logging

logger = logging.getLogger(__name__)


def queue_task(task, **kwargs):
    """Send work to Celery. Returns False if the queue is unreachable."""
    try:
        task.delay(**kwargs)
        return True
    except Exception:
        logger.exception("Could not queue %s", getattr(task, "name", task))
        return False
