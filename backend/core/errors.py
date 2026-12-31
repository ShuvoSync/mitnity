"""
How errors reach the user. A 500 error shows only the request ID (see
core/request_id.py); search the log for that ID to find the full error.
"""
import logging

from django.http import JsonResponse
from rest_framework.views import exception_handler as drf_exception_handler


def exception_handler(exc, context):
    """Expected errors become JSON; unexpected ones are logged by module."""
    response = drf_exception_handler(exc, context)
    if response is not None:
        code = getattr(exc, "get_codes", lambda: None)()
        if isinstance(code, str) and isinstance(response.data, dict):
            response.data.setdefault("code", code)
        return response
    module = type(context["view"]).__module__
    logging.getLogger(module).error(
        "Unexpected error in %s", type(context["view"]).__name__, exc_info=exc
    )
    return None  # Django then calls server_error below


def server_error(request):
    """Never shows internal details to the user."""
    return JsonResponse(
        {
            "detail": "Something went wrong on our side.",
            "code": "server_error",
            "request_id": getattr(request, "request_id", None),
        },
        status=500,
    )
