"""
Project model.

OOP concepts demonstrated:
  - Multiple inheritance with mixins (TimeStampedModel + AuditableMixin)
  - Properties: member_count, is_empty
  - Class methods: Project.for_user() as a named query constructor
  - Instance methods: add_member(), remove_member() with guards
  - __str__ and __repr__ dunder methods
"""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q, QuerySet

from apps.core.models import AuditableMixin, TimeStampedModel


class Project(TimeStampedModel, AuditableMixin):
    """
    A project groups related tasks together.

    Inherits from `TimeStampedModel` (timestamps) and `AuditableMixin`
    (created_by / updated_by FKs) via multiple inheritance.  Python's MRO
    correctly layers the abstract bases so no DB table duplication occurs.
    """

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_projects",
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="member_projects",
        blank=True,
    )
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")

    class Meta:
        verbose_name = "Project"
        verbose_name_plural = "Projects"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["owner"]),
        ]

    # ── Dunder methods ────────────────────────────────────────────────────────

    def __str__(self) -> str:
        return f"{self.name} (owner: {self.owner.email})"

    def __repr__(self) -> str:
        return f"<Project pk={self.pk} name={self.name!r} owner={self.owner.email!r}>"

    # ── Properties ────────────────────────────────────────────────────────────

    @property
    def member_count(self) -> int:
        """Total collaborators, including the owner."""
        return self.members.count() + 1

    @property
    def is_empty(self) -> bool:
        """True if the project has no tasks yet."""
        return not self.tasks.exists()

    @property
    def completion_rate(self) -> float:
        """
        Percentage of tasks in 'done' status (0.0 – 100.0).

        Encapsulates the calculation as a property so any template or
        serializer can use it without duplicating the math.
        """
        total = self.tasks.count()
        if total == 0:
            return 0.0
        done = self.tasks.filter(status="done").count()
        return round((done / total) * 100, 1)

    # ── Class methods ─────────────────────────────────────────────────────────

    @classmethod
    def for_user(cls, user) -> QuerySet["Project"]:
        """
        Named query constructor — returns all projects visible to a user.

        Using a classmethod instead of a standalone function keeps the
        query logic attached to the model it belongs to, and lets callers
        write `Project.for_user(request.user)` instead of repeating the
        Q-expression everywhere.
        """
        return (
            cls.objects.filter(Q(owner=user) | Q(members=user))
            .distinct()
            .select_related("owner")
            .prefetch_related("members")
        )

    @classmethod
    def create_with_owner(cls, owner, name: str, description: str = "", **kwargs) -> "Project":
        """
        Alternative constructor — creates a project and auto-stamps audit fields.

        Pattern: factory classmethod that bundles multiple steps (create +
        audit stamp) into a single, intent-revealing call.
        """
        return cls.objects.create(
            owner=owner,
            name=name,
            description=description,
            created_by=owner,
            updated_by=owner,
            **kwargs,
        )

    # ── Instance methods ──────────────────────────────────────────────────────

    def add_member(self, user) -> bool:
        """
        Add a user to the project's member list.

        Encapsulates the guard (don't double-add the owner) and the M2M
        operation so callers use intention-revealing language.

        Returns True if the user was added, False if they were already a member
        or are the owner.
        """
        if user == self.owner or self.members.filter(pk=user.pk).exists():
            return False
        self.members.add(user)
        return True

    def remove_member(self, user) -> bool:
        """
        Remove a user from the project's member list.

        Guards against removing the owner (they are not in `members` anyway,
        but being explicit makes the intent clear).

        Returns True if removed, False if not a member.
        """
        if user == self.owner:
            return False
        if not self.members.filter(pk=user.pk).exists():
            return False
        self.members.remove(user)
        return True

    def has_member(self, user) -> bool:
        """True if the user can access this project (owner or member)."""
        return self.owner == user or self.members.filter(pk=user.pk).exists()
