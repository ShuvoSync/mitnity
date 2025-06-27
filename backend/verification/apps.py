from django.apps import AppConfig
from django.conf import settings


class VerificationConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'verification'

    def ready(self):
        # Set default verification settings if not defined
        default_settings = {
            'DEFAULT_EXPIRY_MINUTES': 10,  # Default expiry time if not specified by purpose
            'EXPIRY_MINUTES_BY_PURPOSE': {
                'account_verify': 1440,  # 24 hours
                'forgot_password': 30,   # 30 minutes
                'email_change': 15,      # 15 minutes
                'phone_change': 15,      # 15 minutes
                'add_email': 15,         # 15 minutes
                'add_phone': 15,         # 15 minutes
                'two_factor': 5,         # 5 minutes
                'device_verify': 10,     # 10 minutes
                'payment_confirm': 10,   # 10 minutes
                'withdrawal_confirm': 10  # 10 minutes
            },
            'MAX_ATTEMPTS_PER_CODE': 3,      # Max attempts per individual code
            'MAX_ATTEMPTS_PER_VERIFICATION': 10,  # Max total attempts per verification instance
            'RESEND_COOLDOWN': 60,           # Seconds to wait before allowing resend
            'CODE_LENGTH': 6,
            'SECRET_KEY': settings.SECRET_KEY,  # Use Django's secret key by default
        }
        
        if not hasattr(settings, 'VERIFICATION_SETTINGS'):
            settings.VERIFICATION_SETTINGS = {}
            
        for key, value in default_settings.items():
            if key not in settings.VERIFICATION_SETTINGS:
                settings.VERIFICATION_SETTINGS[key] = value
