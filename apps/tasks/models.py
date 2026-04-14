"""
Task and Comment models.

OOP concepts demonstrated:
  - Multiple inheritance: Task(TimeStampedModel, SoftDeleteMixin, AuditableMixin)
  - Inner classes (TextChoices): Status and Priority are namespace-scoped enums
  - Properties: computed attributes that read like data but contain logic
  - Class methods: alternative constructors (`Task.create_for_project`)
  - Static methods: pure utility functions attached to the class namespace
  - __str__, __repr__: dunder methods for human-readable and debug representations
"""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import AuditableMixin, SoftDeleteMixin, TimeStampedModel


class Task(TimeStampedModel, SoftDeleteMixin, AuditableMixin):
    """
    A unit of work belonging to a project.

    Inherits from three base classes:
      - TimeStampedModel  → created_at, updated_at
      - SoftDeleteMixin   → soft_delete(), restore(), is_deleted flag
      - AuditableMixin    → created_by, updated_by FKs

    Python's Method Resolution Order (MRO) ensures each mixin's Meta and
    save() hooks are composed correctly.
    """

    # ── Inner classes (Encapsulated enums) ───────────────────────────────────

    class Status(models.TextChoices):
        """
        Encapsulated status enum — lives inside Task, not at module level,
        so it's impossible to accidentally use a ProjectStatus where a
        TaskStatus is expected.
        """
        TODO = "todo", "To Do"
        IN_PROGRESS = "in_progress", "In Progress"
        DONE = "done", "Done"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    # ── Fields ───────────────────────────────────────────────────────────────

    project = models.ForeignKey(
        "projects.Project",
        on_delete=models.CASCADE,
        related_name="tasks",
    )
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True, default="")
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tasks",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.TODO,
        db_index=True,
    )
    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        db_index=True,
    )
    due_date = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = "Task"
        verbose_name_plural = "Tasks"
        ordering = ["-created_at"]
        indexes = [
            # Composite index for the most common query:
            # "give me all in_progress tasks for project X"
            models.Index(fields=["project", "status"]),
        ]

    # ── Dunder methods ────────────────────────────────────────────────────────

    def __str__(self) -> str:
        """User-facing string — shows in admin dropdowns and shell."""
        return f"[{self.get_status_display()}] {self.title}"

    def __repr__(self) -> str:
        """Debug-friendly representation with all key fields."""
        return (
            f"<Task pk={self.pk} title={self.title!r} "
            f"status={self.status!r} priority={self.priority!r}>"
        )

    # ── Properties (computed attributes) ─────────────────────────────────────

    @property
    def is_overdue(self) -> bool:
        """
        True if the task has a due date that has already passed and it
        isn't done yet.

        Encapsulates the "overdue" business rule in one place — views,
        serializers, and templates all read the same property rather than
        duplicating the condition.
        """
        if not self.due_date:
            return False
        return self.due_date < timezone.now().date() and self.status != self.Status.DONE

    @property
    def is_assigned(self) -> bool:
        """Convenience property — avoids `task.assignee is not None` everywhere."""
        return self.assignee_id is not None

    @property
    def priority_weight(self) -> int:
        """
        Numeric weight for sorting mixed-priority task lists.

        Demonstrates that properties can contain non-trivial logic while
        still being consumed as plain attributes.
        """
        weights = {
            self.Priority.LOW: 1,
            self.Priority.MEDIUM: 2,
            self.Priority.HIGH: 3,
        }
        return weights.get(self.priority, 0)

    # ── Class methods (alternative constructors) ──────────────────────────────

    @classmethod
    def create_for_project(
        cls,
        project,
        title: str,
        created_by=None,
        priority: str = Priority.MEDIUM,
        **kwargs,
    ) -> "Task":
        """
        Alternative constructor — creates and returns a persisted Task.

        Class methods as constructors is a classic Python OOP pattern.
        They live on the class (not the instance) and return `cls(...)`,
        which means subclasses can override them cleanly.
        """
        return cls.objects.create(
            project=project,
            title=title,
            priority=priority,
            created_by=created_by,
            updated_by=created_by,
            **kwargs,
        )

    @classmethod
    def get_overdue_for_project(cls, project) -> models.QuerySet:
        """
        Named query — all overdue tasks for a given project.

        Placing this on the model keeps the business rule close to the data
        and makes it reusable from views, services, and management commands
        without duplicating the filter logic.
        """
        return cls.objects.filter(
            project=project,
            is_deleted=False,
            due_date__lt=timezone.now().date(),
            status__in=[cls.Status.TODO, cls.Status.IN_PROGRESS],
        ).select_related("assignee")

    # ── Static methods (pure utility) ─────────────────────────────────────────

    @staticmethod
    def is_valid_status_transition(current: str, new: str) -> bool:
        """
        Validate that a status transition makes sense.

        Static method because it needs no access to `self` or `cls` — it's
        pure logic.  Attaching it to the class keeps it in the right namespace.

        Allowed transitions:
            todo → in_progress
            in_progress → done
            in_progress → todo   (reopen)
            done → in_progress   (reopen)
        """
        allowed: dict[str, set[str]] = {
            Task.Status.TODO: {Task.Status.IN_PROGRESS},
            Task.Status.IN_PROGRESS: {Task.Status.TODO, Task.Status.DONE},
            Task.Status.DONE: {Task.Status.IN_PROGRESS},
        }
        return new in allowed.get(current, set())

    # ── Instance methods (behaviour) ─────────────────────────────────────────

    def transition_to(self, new_status: str, actor=None) -> None:
        """
        Move the task to a new status, enforcing the allowed transitions.

        Encapsulates the validation + save in one method so no caller can
        bypass the business rule by writing `task.status = 'done'; task.save()`.
        """
        if not self.is_valid_status_transition(self.status, new_status):
            raise ValueError(
                f"Cannot transition task from '{self.status}' to '{new_status}'."
            )
        self.status = new_status
        if actor:
            self.updated_by = actor
        self.save(update_fields=["status", "updated_by", "updated_at"])

    def assign_to(self, user, actor=None) -> None:
        """
        Assign the task to a user.

        Wraps the field mutation + save so callers use intent-revealing
        language: `task.assign_to(user)` instead of raw field updates.
        """
        self.assignee = user
        if actor:
            self.updated_by = actor
        self.save(update_fields=["assignee", "updated_by", "updated_at"])


class Comment(TimeStampedModel):
    """
    A comment left by a team member on a task.

    Inherits only from TimeStampedModel — comments don't need soft-delete
    or audit tracking, demonstrating selective mixin usage.
    """

    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    body = models.TextField()

    class Meta:
        verbose_name = "Comment"
        verbose_name_plural = "Comments"
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"Comment by {self.author.email} on '{self.task.title}'"

    def __repr__(self) -> str:
        return f"<Comment pk={self.pk} author={self.author.email!r}>"
