"""
Nested URL patterns for tasks under a project.

Imported by apps/projects/urls.py as:
    /api/projects/{project_pk}/tasks/

Kept separate from tasks/urls.py to avoid the circular import that would
occur if tasks/urls.py imported ProjectViewSet directly.
"""

from django.urls import path

from .views import TaskViewSet

urlpatterns = [
    path(
        "",
        TaskViewSet.as_view({"get": "list", "post": "create"}),
        name="task-list",
    ),
    path(
        "<int:pk>/",
        TaskViewSet.as_view({
            "get": "retrieve",
            "put": "update",
            "patch": "partial_update",
            "delete": "destroy",
        }),
        name="task-detail",
    ),
]
