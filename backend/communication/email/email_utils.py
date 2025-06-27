from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
import logging

logger = logging.getLogger(__name__)

def send_verification_email(to_email, code, purpose, user=None):
    """
    Send verification email using Django's email backend
    """
    try:
        subject = f"Your verification code for {purpose}"
        
        # Render email template
        context = {
            'code': code,
            'purpose': purpose,
            'user': user
        }
        
        # Plain text version
        text_content = render_to_string('email/verification_code.txt', context)
        
        # HTML version
        html_content = render_to_string('email/verification_code.html', context)
        
        # Send email
        send_mail(
            subject=subject,
            message=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[to_email],
            html_message=html_content,
            fail_silently=False
        )
        
        logger.info(f"Verification email sent successfully to {to_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send verification email to {to_email}: {str(e)}")
        raise
