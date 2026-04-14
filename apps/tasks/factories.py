"""
Task factory.

OOP concepts demonstrated:
  - Factory pattern: a dedicated class whose sole job is constructing Task
    objects in different configurations, keeping all default-value logic
    in one place rather than scattered across tests and views
  - Class methods as named constructors: `TaskFactory.make_todo()`,
    `TaskFactory.make_high_priority()` etc.
  - Static method: `TaskFactory.bulk_create()` spans multiple instances
"""

from __future__ import annotations

from typing import Any

from .models import Task


class TaskFactory:
    """
    Centralised factory for creating Task instances.

    Instead of constructing tasks with `Task.objects.create(...)` everywhere
    (with all the default arguments repeated), callers use named factory
    methods that encode the intent:

        task = TaskFactory.make_todo(project=p, title="Fix bug")
        urgent = TaskFactory.make_high_priority(project=p, title="Deploy now")

    This keeps default values in one place.  Changing the default priority
    from 'medium' to 'high' requires editing one line here, not hunting
    across the codebase.
    """

    @classmethod
    def make_todo(cls, project, title: str, **kwargs: Any) -> Task:
        """Create a 'To Do' task with default medium priority."""
        return Task.objects.create(
            project=project,
            title=title,
            status=Task.Status.TODO,
            priority=kwargs.pop("priority", Task.Priority.MEDIUM),
            **kwargs,
        )

    @classmethod
    def make_high_priority(cls, project, title: str, **kwargs: Any) -> Task:
        """Create a high-priority task, useful for urgent items."""
        return Task.objects.create(
            project=project,
            title=title,
            priority=Task.Priority.HIGH,
            status=kwargs.pop("status", Task.Status.TODO),
            **kwargs,
        )

    @classmethod
    def make_assigned(cls, project, title: str, assignee, **kwargs: Any) -> Task:
        """Create a task that is immediately assigned to someone."""
        return Task.objects.create(
            project=project,
            title=title,
            assignee=assignee,
            status=kwargs.pop("status", Task.Status.IN_PROGRESS),
            priority=kwargs.pop("priority", Task.Priority.MEDIUM),
            **kwargs,
        )

    @staticmethod
    def bulk_create(project, titles: list[str], **shared_kwargs: Any) -> list[Task]:
        """
        Create multiple tasks at once, all sharing the same project and kwargs.

        Static method because no class or instance state is needed —
        it's a pure utility that lives in this namespace for convenience.
        """
        tasks = [
            Task(project=project, title=title, **shared_kwargs)
            for title in titles
        ]
        return Task.objects.bulk_create(tasks)
