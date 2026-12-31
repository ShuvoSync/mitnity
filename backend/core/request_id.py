"""
Gives every request an ID. It appears in the X-Request-ID response header and
in every log line written while that request runs.
"""
import logging
import uuid
from contextvars import ContextVar

request_id_var = ContextVar("request_id", default="-")


class RequestIDMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.request_id = uuid.uuid4().hex[:12]
        token = request_id_var.set(request.request_id)
        try:
            response = self.get_response(request)
            response["X-Request-ID"] = request.request_id
            return response
        finally:
            request_id_var.reset(token)


class RequestIDFilter(logging.Filter):
    def filter(self, record):
        # Django writes some lines after the request has finished; those carry
        # the request object instead.
        request = getattr(record, "request", None)
        record.request_id = getattr(request, "request_id", request_id_var.get())
        return True
