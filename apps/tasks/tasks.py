"""
Async task wrappers.

Since Docker has been removed from this project, Celery is no longer
running as a separate worker process.  Notifications are now sent
synchronously via the NotificationService (Strategy pattern) in
apps/tasks/services.py.

This file is kept as a thin shim in case you re-introduce a task queue
later — swap the `run_sync` call for `.delay()` and you're done.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def send_task_assignment_email(task_id: int, assignee_id: int) -> str:
    """
    Send an email notification when a task is assigned.

    Previously this was a Celery @shared_task.  It now runs synchronously
    because the AssignTaskService handles notification directly via
    NotificationService.  This function is retained so existing call-sites
    don't need to change — call it like a normal function.
    """
    from django.contrib.auth import get_user_model
    from apps.tasks.models import Task
    from apps.core.notifications import (
        EmailNotificationStrategy,
        NotificationPayload,
        NotificationService,
    )

    User = get_user_model()

    try:
        task = Task.objects.select_related("project", "assignee").get(pk=task_id)
        assignee = User.objects.get(pk=assignee_id)

        payload = NotificationPayload(
            recipient_email=assignee.email,
            recipient_name=assignee.first_name or assignee.username,
            subject=f"[TaskFlow] You've been assigned: {task.title}",
            body=(
                f"Hi {assignee.first_name or assignee.username},\n\n"
                f"You've been assigned a task in '{task.project.name}':\n\n"
                f"  Task     : {task.title}\n"
                f"  Priority : {task.get_priority_display()}\n"
                f"  Due date : {task.due_date or 'Not set'}\n\n"
                "Log in to TaskFlow to view details."
            ),
        )

        service = NotificationService(EmailNotificationStrategy())
        service.notify(payload)

        logger.info("Assignment notification sent to %s", assignee.email)
        return f"Notification sent to {assignee.email}"

    except Exception as exc:
        logger.error("Failed to send assignment notification: %s", exc)
        return f"Failed: {exc}"
