"""
Celery application definition.

Loaded via config/__init__.py so that `@shared_task` works across all apps
without circular imports.
"""

import os
from celery import Celery

# Tell Celery which Django settings module to use
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

app = Celery("taskflow")

# Pull all CELERY_* variables from Django settings
app.config_from_object("django.conf:settings", namespace="CELERY")

# Auto-discover tasks in every installed app's tasks.py
app.autodiscover_tasks()
