# communication: sending verification email and SMS

## backend/communication/tasks.py
RETRY = {'autoretry_for': (Exception,), 'retry_backoff': 10, 'max_retries': 3, 'ignore_result': True}
def send_verification_email(to, code, purpose, minutes)
def send_verification_sms(to, code, purpose, minutes)  [raises RuntimeError]
