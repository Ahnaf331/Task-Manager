"""Root URL configuration for TaskFlow API."""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Admin panel
    path("admin/", admin.site.urls),

    # API v1
    path("api/auth/", include("apps.users.urls", namespace="users")),
    path("api/projects/", include("apps.projects.urls", namespace="projects")),
    path("api/tasks/", include("apps.tasks.urls", namespace="tasks")),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
