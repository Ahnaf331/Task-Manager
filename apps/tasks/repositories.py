"""
Task repository.

All Task + Comment ORM queries live here.
Views and services import the repository rather than writing .filter() inline.
"""

from __future__ import annotations

from django.db.models import QuerySet

from apps.core.repositories import BaseRepository

from .models import Comment, Task


class TaskRepository(BaseRepository[Task]):
    """Encapsulates all data-access for the Task model."""

    def get_all(self) -> QuerySet[Task]:
        return Task.objects.select_related("assignee", "project")

    def get_by_id(self, pk: int) -> Task | None:
        return (
            Task.objects.filter(pk=pk)
            .select_related("assignee", "project", "created_by")
            .first()
        )

    def get_active(self) -> QuerySet[Task]:
        """Exclude soft-deleted tasks."""
        return self.get_all().filter(is_deleted=False)

    def get_for_project(self, project) -> QuerySet[Task]:
        """All active tasks belonging to a project."""
        return (
            self.get_active()
            .filter(project=project)
            .prefetch_related("comments")
        )

    def get_overdue(self, project) -> QuerySet[Task]:
        """
        Active, incomplete, past-due tasks.
        Delegates to the named model classmethod.
        """
        return Task.get_overdue_for_project(project)

    def filter_by(
        self,
        project,
        status: str | None = None,
        priority: str | None = None,
        search: str | None = None,
    ) -> QuerySet[Task]:
        """
        Flexible filter for list views.

        All query parameters are optional — only the ones provided are applied.
        This avoids N different query methods for each filter combination.
        """
        qs = self.get_for_project(project)
        if status:
            qs = qs.filter(status=status)
        if priority:
            qs = qs.filter(priority=priority)
        if search:
            qs = qs.filter(title__icontains=search) | qs.filter(description__icontains=search)
        return qs


class CommentRepository(BaseRepository[Comment]):
    """Encapsulates all data-access for the Comment model."""

    def get_all(self) -> QuerySet[Comment]:
        return Comment.objects.select_related("author", "task")

    def get_by_id(self, pk: int) -> Comment | None:
        return Comment.objects.filter(pk=pk).select_related("author").first()

    def get_active(self) -> QuerySet[Comment]:
        return self.get_all()

    def get_for_task(self, task: Task) -> QuerySet[Comment]:
        return self.get_all().filter(task=task).order_by("created_at")
