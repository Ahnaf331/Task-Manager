"""
config package initialiser.

Importing the Celery app here ensures it is initialised before Django's
app registry, which is required for the @shared_task decorator to work.
"""

from .celery import app as celery_app  # noqa: F401

__all__ = ["celery_app"]
