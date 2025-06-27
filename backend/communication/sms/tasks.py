from celery import shared_task
from communication.sms.handlers import SMSHandler
import logging

logger = logging.getLogger(__name__)

@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 3, "countdown": 60},
)
def send_verification_sms(self, to, template=None, context=None):
    """Task to send verification SMS asynchronously."""
    try:
        code = context.get('code') if context else None
        purpose = context.get('purpose') if context else None
        
        # Construct message
        message = f"Your verification code for {purpose}: {code}"
        
        # Send SMS using handler
        SMSHandler.send_sms(
            to_number=to,
            message=message,
            template_name=template,
            context=context
        )
        
        return {"status": "success", "to": to}
        
    except Exception as e:
        logger.error(f"Failed to send verification SMS: {str(e)}")
        raise
