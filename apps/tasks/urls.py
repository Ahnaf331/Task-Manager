"""
URL patterns for the tasks app.

This module is included twice:
1. From config/urls.py  → /api/tasks/          (assign + comments)
2. From projects/urls.py → /api/projects/{project_pk}/tasks/  (CRUD)

The TaskViewSet only appears under /projects/ since every task belongs to
a project. The assign and comment routes live at the top-level /tasks/.
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AssignTaskView, CommentViewSet, TaskViewSet

# ── Top-level task routes (/api/tasks/) ──────────────────────────────────────
router = DefaultRouter()
router.register(r"(?P<task_pk>[^/.]+)/comments", CommentViewSet, basename="task-comments")

# ── Nested task CRUD (/api/projects/{project_pk}/tasks/) ─────────────────────
# This is what projects/urls.py includes; app_name is set by the calling include()
task_nested_urlpatterns = [
    path("", TaskViewSet.as_view({"get": "list", "post": "create"}), name="task-list"),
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

# ── Exported urlpatterns (top-level) ─────────────────────────────────────────
urlpatterns = [
    path("<int:pk>/assign/", AssignTaskView.as_view(), name="assign"),
    path("", include(router.urls)),
]
