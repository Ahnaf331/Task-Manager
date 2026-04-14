"""
Project service classes.

OOP concepts demonstrated:
  - Inheritance from BaseService (ABC) — concrete services implement
    `_validate()` and `_run()` while the Template Method in BaseService
    guarantees they always run in order
  - Encapsulation: all ORM calls are hidden inside service methods;
    views only call service.execute()
  - Single Responsibility: each service class does exactly one thing
"""

from __future__ import annotations

from typing import Any

from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.core.services import BaseService

from .models import Project


class CreateProjectService(BaseService[Project]):
    """
    Creates a new project owned by the given user.

    Inherits from BaseService[Project] — the generic parameter tells readers
    (and static analysers) that execute() returns a Project instance.
    """

    def __init__(self, owner, name: str, description: str = "") -> None:
        self.owner = owner
        self.name = name
        self.description = description

    def _validate(self) -> None:
        """Ensure the owner is active and the name is not blank."""
        if not self.owner.is_active:
            raise ValidationError("Inactive users cannot create projects.")
        if not self.name.strip():
            raise ValidationError({"name": "Project name cannot be blank."})

    def _run(self, **kwargs: Any) -> Project:
        """Delegate to the model's factory classmethod."""
        return Project.create_with_owner(
            owner=self.owner,
            name=self.name.strip(),
            description=self.description,
        )


class AddMemberService(BaseService[bool]):
    """
    Adds a user to an existing project.

    Only the project owner may add members.  Returns True on success.
    """

    def __init__(self, project: Project, actor, user_to_add) -> None:
        self.project = project
        self.actor = actor
        self.user_to_add = user_to_add

    def _validate(self) -> None:
        if self.project.owner != self.actor:
            raise PermissionDenied("Only the project owner can add members.")
        if not self.user_to_add.is_active:
            raise ValidationError("Cannot add an inactive user to a project.")

    def _run(self, **kwargs: Any) -> bool:
        return self.project.add_member(self.user_to_add)


class RemoveMemberService(BaseService[bool]):
    """
    Removes a user from a project.

    The owner cannot remove themselves (use DeleteProjectService instead).
    """

    def __init__(self, project: Project, actor, user_to_remove) -> None:
        self.project = project
        self.actor = actor
        self.user_to_remove = user_to_remove

    def _validate(self) -> None:
        if self.project.owner != self.actor:
            raise PermissionDenied("Only the project owner can remove members.")
        if self.user_to_remove == self.actor:
            raise ValidationError("The owner cannot remove themselves from the project.")

    def _run(self, **kwargs: Any) -> bool:
        return self.project.remove_member(self.user_to_remove)
