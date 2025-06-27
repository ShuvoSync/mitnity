from django.conf import settings
from django.template.loader import render_to_string
import logging

logger = logging.getLogger(__name__)

class EmailHandler:
    """
    Email handler for sending emails
    Currently in test mode - just logs the emails
    """
    
    @classmethod
    def send_email(cls, to_email, subject, template_name, context=None):
        """
        Send an email using the configured email backend
        Currently in test mode - just logs the email
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            template_name: Name of the email template
            context: Template context variables
        """
        try:
            # In test mode, just log the email
            logger.info(f"[TEST MODE] Sending email to: {to_email}")
            logger.info(f"[TEST MODE] Subject: {subject}")
            logger.info(f"[TEST MODE] Template: {template_name}")
            logger.info(f"[TEST MODE] Context: {context}")
            
            # Return success in test mode
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {str(e)}")
            raise
