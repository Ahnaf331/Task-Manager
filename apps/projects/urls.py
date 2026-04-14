"""URL patterns for the projects app."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ProjectViewSet

app_name = "projects"

router = DefaultRouter()
router.register("", ProjectViewSet, basename="project")

# The router produces:
#   GET    /api/projects/              → list
#   POST   /api/projects/              → create
#   GET    /api/projects/{id}/         → retrieve
#   PUT    /api/projects/{id}/         → update
#   PATCH  /api/projects/{id}/         → partial_update
#   DELETE /api/projects/{id}/         → destroy
#   GET    /api/projects/{id}/report/  → report (custom action)

urlpatterns = [
    path("", include(router.urls)),
    # Nested task routes: /api/projects/{project_pk}/tasks/
    # We import task_nested_urlpatterns here to avoid circular imports
    path("<int:project_pk>/tasks/", include(("apps.tasks.urls_nested", "project-tasks"))),
]
