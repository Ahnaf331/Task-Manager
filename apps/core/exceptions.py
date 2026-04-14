"""
Custom DRF exception handler.

Wraps all error responses in a consistent JSON envelope:

    {
        "success": false,
        "errors": { "field": ["message"] },
        "message": "Human-readable summary"
    }
"""

import logging
from typing import Any

from django.core.exceptions import PermissionDenied
from django.http import Http404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def custom_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """Return a unified error envelope for all API errors."""

    # Let DRF build the default response first
    response = exception_handler(exc, context)

    if response is None:
        # Handle non-DRF Django exceptions
        if isinstance(exc, Http404):
            response = Response(status=status.HTTP_404_NOT_FOUND)
            response.data = {"detail": "Not found."}
        elif isinstance(exc, PermissionDenied):
            response = Response(status=status.HTTP_403_FORBIDDEN)
            response.data = {"detail": "Permission denied."}
        else:
            logger.exception("Unhandled exception: %s", exc)
            return None

    # Build the unified envelope
    errors = response.data
    message = _extract_message(errors)

    response.data = {
        "success": False,
        "message": message,
        "errors": errors,
    }

    return response


def _extract_message(errors: Any) -> str:
    """Extract a short human-readable summary from the error data."""
    if isinstance(errors, dict):
        for value in errors.values():
            if isinstance(value, list) and value:
                first = value[0]
                return str(first) if not isinstance(first, dict) else "Validation error."
            if isinstance(value, str):
                return value
    if isinstance(errors, list) and errors:
        return str(errors[0])
    return "An error occurred."
