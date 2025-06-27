import hashlib
import hmac
import time
from django.conf import settings
from django_redis import get_redis_connection
from django.utils import timezone
from verification.exceptions import RateLimitError

class CodeManager:
    """
    Manages verification code generation and verification using deterministic approach.
    No need to store original codes - they are generated deterministically based on
    verification ID and time window.
    """
    CODE_LENGTH = 6
    CACHE_PREFIX = "verification_attempt:"  # Only stores attempt counts
    TIME_WINDOW = 5 * 60 # 5 minutes - window for same code
    MAX_ATTEMPTS = 3   # Maximum verification attempts per code
    
    @staticmethod
    def get_cache_key(verification_id):
        """Get cache key for attempt counting"""
        return f"{CodeManager.CACHE_PREFIX}{verification_id}"
    
    @staticmethod
    def get_time_window(timestamp=None):
        """Get the current time window (5-minute blocks)"""
        ts = timestamp or time.time()
        return int(ts - (ts % CodeManager.TIME_WINDOW))
    
    @staticmethod
    def generate_code(verification_id, timestamp=None, verification_obj=None):
        """
        Generate a deterministic 6-digit code based on:
        - Verification ID
        - Current time window
        - Server secret key
        
        Same inputs will generate same code within time window
        """
        # Get current time window
        time_window = CodeManager.get_time_window(timestamp)
        
        # Create a unique string combining verification_id and time window
        unique_string = f"{verification_id}:{time_window}"
        
        # Use HMAC with server's secret key for secure deterministic generation
        secret_key = settings.VERIFICATION_SETTINGS['SECRET_KEY'].encode()
        hmac_obj = hmac.new(secret_key, unique_string.encode(), hashlib.sha256)
        
        # Convert first 6 bytes of hash to integers and map to digits
        hash_bytes = hmac_obj.digest()[:6]
        code_digits = [str(hash_byte % 10) for hash_byte in hash_bytes]
        
        code = ''.join(code_digits)

        # Store code and increment generation count if needed
        if verification_obj:
            # Only increment if this is a new time window
            last_window = None
            if verification_obj.last_attempt_at:
                last_window = CodeManager.get_time_window(verification_obj.last_attempt_at.timestamp())
            
            if last_window != time_window:
                verification_obj.codes_generated += 1
                verification_obj.save(update_fields=['codes_generated'])

        return code
    
    @staticmethod
    def store_code(verification_id, code, verification_obj=None):
        """Store the code in Redis"""
        if verification_obj:
            verification_obj.codes_generated += 1
            verification_obj.save(update_fields=['codes_generated'])
        redis_conn = get_redis_connection("verification")
        cache_key = CodeManager.get_cache_key(verification_id)
        redis_conn.set(cache_key, code)
    
    @staticmethod
    def verify_code(verification_id, code, verification_obj=None, request=None, timestamp=None):
        """
        Verify the provided code by:
        1. Checking if it matches current window's code
        2. Checking attempt limits
        """
        redis_conn = get_redis_connection("verification")
        cache_key = CodeManager.get_cache_key(verification_id)
        
        # Check attempt limits
        attempts = redis_conn.get(cache_key)
        if attempts and int(attempts.decode()) >= CodeManager.MAX_ATTEMPTS:
            return False
            
        # Generate expected code for current window
        expected_code = CodeManager.generate_code(verification_id, timestamp)
        
        # If code doesn't match current window, try previous window
        if code != expected_code:
            prev_window = CodeManager.get_time_window(timestamp) - CodeManager.TIME_WINDOW
            prev_code = CodeManager.generate_code(verification_id, prev_window)
            if code != prev_code:
                # Record failed attempt
                CodeManager.record_attempt(verification_id)
                if verification_obj:
                    verification_obj.record_historical_attempt(request)
                return False
        
        # Record successful attempt
        if verification_obj:
            verification_obj.record_historical_attempt(request)
        
        return True
    
    @staticmethod
    def record_attempt(verification_id):
        """Record a verification attempt"""
        redis_conn = get_redis_connection("verification")
        cache_key = CodeManager.get_cache_key(verification_id)
        
        # Use pipeline for atomic operations
        with redis_conn.pipeline() as pipe:
            # Increment attempt counter
            pipe.incr(cache_key)
            # Set expiry if not set
            pipe.expire(cache_key, CodeManager.TIME_WINDOW)
            pipe.execute()
    
    @staticmethod
    def get_attempts_left(verification_id):
        """Get remaining verification attempts"""
        redis_conn = get_redis_connection("verification")
        cache_key = CodeManager.get_cache_key(verification_id)
        
        attempts = redis_conn.get(cache_key)
        if not attempts:
            return CodeManager.MAX_ATTEMPTS
            
        return max(0, CodeManager.MAX_ATTEMPTS - int(attempts.decode()))
    
    
    @staticmethod
    def reset_attempts(verification_id):
        """Reset attempt counter"""
        redis_conn = get_redis_connection("verification")
        cache_key = CodeManager.get_cache_key(verification_id)
        redis_conn.delete(cache_key)
    
    @staticmethod
    def delete_attempts(verification_id, verification_obj=None):
        """
        Clear attempt counter from Redis.
        If verification_obj is provided, saves the attempt count to the model first.
        """
        redis_conn = get_redis_connection("verification")
        cache_key = CodeManager.get_cache_key(verification_id)

        if verification_obj:
            # Get current attempts before deleting
            current_attempts = CodeManager.get_current_attempts(verification_id)
            if current_attempts > 0:
                # Calculate new total attempts
                verification_obj.total_attempts = (verification_obj.total_attempts or 0) + current_attempts
                verification_obj.save(update_fields=['total_attempts'])
        
        # Delete from Redis
        redis_conn.delete(cache_key) 
