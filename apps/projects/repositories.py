"""
Project repository.

OOP concepts demonstrated:
  - Concrete implementation of the BaseRepository ABC
  - Encapsulation of all Project-specific ORM queries
  - Named query methods that read like business language
"""

from __future__ import annotations

from django.db.models import Count, QuerySet

from apps.core.repositories import BaseRepository

from .models import Project


class ProjectRepository(BaseRepository[Project]):
    """
    All data-access logic for the Project model lives here.

    Views and services call repository methods instead of writing ORM
    expressions inline, which means:
      - ORM details are centralised (easy to change)
      - Views stay thin and readable
      - Repository methods are independently testable
    """

    def get_all(self) -> QuerySet[Project]:
        return Project.objects.select_related("owner").prefetch_related("members")

    def get_by_id(self, pk: int) -> Project | None:
        return Project.objects.filter(pk=pk).select_related("owner").first()

    def get_active(self) -> QuerySet[Project]:
        """All projects (projects have no soft-delete; returns same as get_all)."""
        return self.get_all()

    def get_for_user(self, user) -> QuerySet[Project]:
        """
        Projects visible to a given user (owned or member-of).
        Annotates with task_count for use in list and report views.
        """
        return (
            Project.for_user(user)
            .annotate(task_count=Count("tasks", distinct=True))
        )

    def get_with_stats(self, pk: int) -> Project | None:
        """
        Fetch a single project pre-annotated with its task count.
        Used by the report endpoint to avoid a second COUNT query.
        """
        return (
            Project.objects.filter(pk=pk)
            .select_related("owner")
            .prefetch_related("members")
            .annotate(task_count=Count("tasks", distinct=True))
            .first()
        )
