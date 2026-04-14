"""
Task service classes.

OOP concepts demonstrated:
  - Inheritance: all services extend BaseService[T] with concrete T
  - Encapsulation: Celery dispatch and notification are hidden from views
  - Composition: AssignTaskService composes NotificationService internally
  - Dependency injection: strategy is passed in, not hard-coded
  - Single Responsibility: each class has exactly one reason to change
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.core.notifications import (
    EmailNotificationStrategy,
    NotificationPayload,
    NotificationService,
)
from apps.core.services import BaseService

from .models import Comment, Task


class CreateTaskService(BaseService[Task]):
    """
    Creates a new task within a project.

    The view passes the validated data; this service applies business rules
    (e.g. only project members can create tasks) before persisting.
    """

    def __init__(self, project, actor, title: str, **task_fields: Any) -> None:
        self.project = project
        self.actor = actor
        self.title = title
        self.task_fields = task_fields

    def _validate(self) -> None:
        if not self.project.has_member(self.actor):
            raise PermissionDenied("You are not a member of this project.")
        if not self.title.strip():
            raise ValidationError({"title": "Task title cannot be blank."})

    def _run(self, **kwargs: Any) -> Task:
        return Task.create_for_project(
            project=self.project,
            title=self.title.strip(),
            created_by=self.actor,
            **self.task_fields,
        )


class AssignTaskService(BaseService[Task]):
    """
    Assigns a task to a user and sends a notification.

    Demonstrates composition: this service uses NotificationService
    internally rather than calling send_mail() directly.  The notification
    strategy is injected, making the service fully testable without SMTP.

    Constructor accepts an optional `notification_service` argument so tests
    can inject a SilentNotificationStrategy with one line.
    """

    def __init__(
        self,
        task: Task,
        assignee,
        actor,
        notification_service: NotificationService | None = None,
    ) -> None:
        self.task = task
        self.assignee = assignee
        self.actor = actor
        # Compose with NotificationService (dependency injection)
        self._notification = notification_service or NotificationService.for_environment(
            debug=settings.DEBUG
        )

    def _validate(self) -> None:
        if not self.assignee.is_active:
            raise ValidationError("Cannot assign a task to an inactive user.")

    def _run(self, **kwargs: Any) -> Task:
        # Delegate mutation to the model's instance method (encapsulation)
        self.task.assign_to(self.assignee, actor=self.actor)

        # Build the notification payload (value object)
        payload = NotificationPayload(
            recipient_email=self.assignee.email,
            recipient_name=self.assignee.first_name or self.assignee.username,
            subject=f"[TaskFlow] You've been assigned: {self.task.title}",
            body=(
                f"Hi {self.assignee.first_name or self.assignee.username},\n\n"
                f"You have been assigned a task in '{self.task.project.name}':\n\n"
                f"  Task     : {self.task.title}\n"
                f"  Priority : {self.task.get_priority_display()}\n"
                f"  Due date : {self.task.due_date or 'Not set'}\n\n"
                "Log in to TaskFlow to view details."
            ),
        )

        # Polymorphism: notify() works regardless of the active strategy
        self._notification.notify(payload)
        return self.task


class TransitionTaskStatusService(BaseService[Task]):
    """
    Moves a task to a new status, enforcing the allowed transition rules.

    The static method `Task.is_valid_status_transition()` holds the
    business rule; this service's _validate() delegates to it.
    """

    def __init__(self, task: Task, new_status: str, actor) -> None:
        self.task = task
        self.new_status = new_status
        self.actor = actor

    def _validate(self) -> None:
        if not Task.is_valid_status_transition(self.task.status, self.new_status):
            raise ValidationError(
                f"Transition from '{self.task.status}' to '{self.new_status}' is not allowed."
            )

    def _run(self, **kwargs: Any) -> Task:
        self.task.transition_to(self.new_status, actor=self.actor)
        return self.task


class AddCommentService(BaseService[Comment]):
    """Creates a comment on a task."""

    def __init__(self, task: Task, author, body: str) -> None:
        self.task = task
        self.author = author
        self.body = body

    def _validate(self) -> None:
        if not self.body.strip():
            raise ValidationError({"body": "Comment body cannot be empty."})

    def _run(self, **kwargs: Any) -> Comment:
        return Comment.objects.create(
            task=self.task,
            author=self.author,
            body=self.body.strip(),
        )
