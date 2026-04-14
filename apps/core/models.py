"""
Abstract base models shared across all apps.

OOP concepts demonstrated here:
  - Abstract base class (TimeStampedModel): shared fields with no DB table of its own
  - Multiple inheritance mixin chain: Task(TimeStampedModel, SoftDeleteMixin, ...)
  - Template Method pattern: subclasses override `get_status_label()` while
    `_get_display_name()` provides the algorithm skeleton
"""

from __future__ import annotations

from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    """
    Abstract base: automatically tracks creation and last-update times.

    Every concrete model in the project inherits from this — they get
    `created_at` and `updated_at` for free without duplicating field
    definitions.  Python's MRO ensures the Meta.abstract flag is respected
    so no database table is created for this class itself.
    """

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]

    def time_since_created(self) -> str:
        """
        Template method — returns a human-readable age string.
        Subclasses can override to customise the format.
        """
        delta = timezone.now() - self.created_at
        days = delta.days
        if days == 0:
            return "today"
        if days == 1:
            return "yesterday"
        return f"{days} days ago"


class SoftDeleteMixin(models.Model):
    """
    Mixin that adds soft-delete behaviour via a `is_deleted` flag.

    Demonstrates the Mixin pattern: a reusable behaviour injected into
    any model through multiple inheritance without creating a hierarchy.

    Usage:
        class Task(TimeStampedModel, SoftDeleteMixin):
            ...

    The model gets a `soft_delete()` method and a `restore()` method.
    Actual deletes from the DB are only done via `hard_delete()`.
    """

    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    def soft_delete(self) -> None:
        """Mark the record as deleted without removing it from the DB."""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])

    def restore(self) -> None:
        """Undo a soft delete."""
        self.is_deleted = False
        self.deleted_at = None
        self.save(update_fields=["is_deleted", "deleted_at"])

    def hard_delete(self) -> None:
        """Permanently remove the record from the database."""
        super().delete()


class AuditableMixin(models.Model):
    """
    Mixin that records who created and last modified a resource.

    Demonstrates composition via mixins: combine with TimeStampedModel to get
    both timestamps AND actor fields with a single line of inheritance.
    """

    created_by = models.ForeignKey(
        "users.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="%(class)s_created",
    )
    updated_by = models.ForeignKey(
        "users.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="%(class)s_updated",
    )

    class Meta:
        abstract = True
