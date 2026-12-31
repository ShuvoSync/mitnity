# communication: sending verification email and SMS

## backend/communication/tasks.py
def send_verification_email(to, code, purpose, minutes)
def send_verification_sms(to, code, purpose, minutes)  [raises RuntimeError]
