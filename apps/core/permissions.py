"""Custom DRF permission classes."""

from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView


class IsProjectMember(BasePermission):
    """
    Allow access only to users who are the project owner or a project member.

    The view must expose `self.get_object()` returning a Project instance,
    or pass the project via `request.project` (set in a mixin).
    """

    message = "You must be a member of this project to perform this action."

    def has_object_permission(self, request: Request, view: APIView, obj) -> bool:
        # Import here to avoid circular imports at module load time
        from apps.projects.models import Project

        if isinstance(obj, Project):
            project = obj
        elif hasattr(obj, "project"):
            project = obj.project
        else:
            return False

        return (
            project.owner == request.user
            or project.members.filter(pk=request.user.pk).exists()
        )


class IsOwnerOrReadOnly(BasePermission):
    """
    Allow any authenticated user to read, but only the resource owner to write.

    The model must have an `owner` or `author` attribute.
    """

    message = "Only the owner can modify this resource."

    def has_object_permission(self, request: Request, view: APIView, obj) -> bool:
        from rest_framework.permissions import SAFE_METHODS

        if request.method in SAFE_METHODS:
            return True

        owner = getattr(obj, "owner", None) or getattr(obj, "author", None)
        return owner == request.user
