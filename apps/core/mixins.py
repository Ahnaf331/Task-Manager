"""
View mixins shared across all apps.

OOP concepts demonstrated:
  - Mixin pattern for views: inject behaviour (ownership check, audit
    stamping) into any ViewSet via multiple inheritance, no copy-paste
  - Method overriding with super(): each mixin hooks into perform_create /
    perform_update without breaking the existing chain
  - Single Responsibility: each mixin does exactly one thing
"""

from __future__ import annotations

from rest_framework.request import Request


class OwnershipMixin:
    """
    View mixin: automatically stamps `owner` on create.

    Inject into any ModelViewSet to set `obj.owner = request.user`
    without writing perform_create in every view.

    Usage:
        class ProjectViewSet(OwnershipMixin, viewsets.ModelViewSet):
            ...
    """

    def perform_create(self, serializer) -> None:
        serializer.save(owner=self.request.user)  # type: ignore[attr-defined]


class AuditStampMixin:
    """
    View mixin: records created_by and updated_by on every write.

    Works with models that inherit from AuditableMixin.
    """

    def perform_create(self, serializer) -> None:
        serializer.save(
            created_by=self.request.user,  # type: ignore[attr-defined]
            updated_by=self.request.user,
        )

    def perform_update(self, serializer) -> None:
        serializer.save(updated_by=self.request.user)  # type: ignore[attr-defined]


class SerializerByActionMixin:
    """
    View mixin: choose a serializer class based on the current action.

    Removes the if/elif chain from get_serializer_class() in every view.

    Usage:
        class TaskViewSet(SerializerByActionMixin, viewsets.ModelViewSet):
            serializer_action_map = {
                "create": TaskCreateSerializer,
                "list":   TaskSerializer,
            }
            serializer_class = TaskSerializer  # fallback
    """

    serializer_action_map: dict[str, type] = {}

    def get_serializer_class(self):
        return self.serializer_action_map.get(  # type: ignore[attr-defined]
            self.action,  # type: ignore[attr-defined]
            super().get_serializer_class(),  # type: ignore[misc]
        )
