class VerificationError(Exception):
    """Base exception for verification-related errors"""
    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code

class VerificationExpiredError(VerificationError):
    """Raised when a verification code has expired"""
    def __init__(self, message="Verification code has expired"):
        super().__init__(message, code="expired")

class VerificationLockedError(VerificationError):
    """Raised when verification is locked due to too many attempts"""
    def __init__(self, message="Account locked due to too many attempts"):
        super().__init__(message, code="locked")

class InvalidVerificationCodeError(VerificationError):
    """Raised when an invalid verification code is provided"""
    def __init__(self, message="Invalid verification code"):
        super().__init__(message, code="invalid_code")

class AlreadyVerifiedError(VerificationError):
    """Raised when attempting to verify an already verified instance"""
    def __init__(self, message="Already verified"):
        super().__init__(message, code="already_verified")

class RateLimitError(VerificationError):
    """Raised when rate limits are exceeded"""
    def __init__(self, message="Rate limit exceeded. Please try again later"):
        super().__init__(message, code="rate_limited")

class InvalidIdentifierError(VerificationError):
    """Raised when an invalid identifier (email/phone) is provided"""
    def __init__(self, message="Invalid identifier provided"):
        super().__init__(message, code="invalid_identifier")

class DuplicateIdentifierError(VerificationError):
    """Raised when attempting to verify a duplicate identifier"""
    def __init__(self, message="This identifier is already in use"):
        super().__init__(message, code="duplicate_identifier") 