from django.conf import settings
import logging

logger = logging.getLogger(__name__)

class SMSHandler:
    """
    SMS handler for sending SMS messages
    Currently in test mode - just logs the messages
    """
    
    @classmethod
    def send_sms(cls, to_number, message, template_name=None, context=None):
        """
        Send an SMS using the configured SMS backend
        Currently in test mode - just logs the SMS
        
        Args:
            to_number: Recipient phone number
            message: SMS message text
            template_name: Optional template name
            context: Optional template context
        """
        try:
            # In test mode, just log the SMS
            logger.info(f"[TEST MODE] Sending SMS to: {to_number}")
            logger.info(f"[TEST MODE] Message: {message}")
            if template_name:
                logger.info(f"[TEST MODE] Template: {template_name}")
            if context:
                logger.info(f"[TEST MODE] Context: {context}")
            
            # Return success in test mode
            return True
            
        except Exception as e:
            logger.error(f"Failed to send SMS to {to_number}: {str(e)}")
            raise
