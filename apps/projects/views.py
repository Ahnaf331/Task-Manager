"""
Views for the projects app.

OOP concepts demonstrated in this file:
  - Mixin composition: ProjectViewSet inherits from SerializerByActionMixin
    and ModelViewSet — MRO handles method resolution cleanly
  - Dependency injection: ProjectRepository is instantiated per-request
    (via get_queryset) rather than at class level, keeping views stateless
  - Template Method: get_queryset() delegates to the repository, the parent
    ViewSet provides the HTTP scaffolding
"""

import logging
from typing import Any

from django.core.cache import cache
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.mixins import SerializerByActionMixin
from apps.core.permissions import IsOwnerOrReadOnly, IsProjectMember

from .models import Project
from .repositories import ProjectRepository
from .serializers import ProjectCreateSerializer, ProjectDetailSerializer, ProjectSerializer
from .services import AddMemberService, CreateProjectService

logger = logging.getLogger(__name__)

REPORT_CACHE_TTL = 60
_repo = ProjectRepository()   # singleton — stateless, safe to share


class ProjectViewSet(SerializerByActionMixin, viewsets.ModelViewSet):
    """
    Full CRUD for projects plus a cached report action.

    Inherits from two parents:
      - SerializerByActionMixin  → provides get_serializer_class() via a map
      - ModelViewSet             → provides list/create/retrieve/update/destroy

    The mixin is listed first so its get_serializer_class() takes precedence
    over ModelViewSet's default implementation (MRO left-to-right).
    """

    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "created_at"]

    # SerializerByActionMixin reads this map in get_serializer_class()
    serializer_action_map = {
        "create": ProjectCreateSerializer,
        "retrieve": ProjectDetailSerializer,
        "update": ProjectDetailSerializer,
        "partial_update": ProjectDetailSerializer,
    }
    serializer_class = ProjectSerializer  # fallback for list + everything else

    def get_queryset(self):
        """Delegate entirely to the repository — no ORM in the view."""
        return _repo.get_for_user(self.request.user)

    def perform_create(self, serializer) -> None:
        """
        Route creation through the service layer so validation and audit
        stamping happen in one place.

        The serializer has already checked input format; the service checks
        business rules (active user, non-blank name, etc.).
        """
        data = serializer.validated_data
        service = CreateProjectService(
            owner=self.request.user,
            name=data["name"],
            description=data.get("description", ""),
        )
        project = service.execute()
        # Update serializer instance so the response contains the new object
        serializer.instance = project

    # ── Custom Actions ─────────────────────────────────────────────────────

    @action(
        detail=True,
        methods=["get"],
        url_path="report",
        permission_classes=[IsAuthenticated, IsProjectMember],
    )
    def report(self, request: Request, pk: int = None) -> Response:
        """
        GET /api/projects/{id}/report/

        Cache-aside: Redis first, DB on miss.
        """
        cache_key = f"project_report_{pk}"
        cached_data = cache.get(cache_key)

        if cached_data is not None:
            logger.debug("Cache HIT for report (key=%s)", cache_key)
            return Response(cached_data)

        logger.debug("Cache MISS for report (key=%s) — hitting DB", cache_key)
        project = self.get_object()
        data = self._build_report(project)
        cache.set(cache_key, data, REPORT_CACHE_TTL)
        return Response(data)

    @action(
        detail=True,
        methods=["post"],
        url_path="members",
        permission_classes=[IsAuthenticated],
    )
    def add_member(self, request: Request, pk: int = None) -> Response:
        """
        POST /api/projects/{id}/members/
        Body: { "user_id": <int> }

        Routes through AddMemberService which enforces the owner-only rule.
        """
        from django.contrib.auth import get_user_model
        from django.shortcuts import get_object_or_404

        User = get_user_model()
        project = self.get_object()
        user_to_add = get_object_or_404(User, pk=request.data.get("user_id"))

        service = AddMemberService(
            project=project,
            actor=request.user,
            user_to_add=user_to_add,
        )
        added = service.execute()

        return Response(
            {
                "success": added,
                "message": (
                    f"{user_to_add.email} added to {project.name}."
                    if added
                    else f"{user_to_add.email} is already a member."
                ),
            },
            status=status.HTTP_200_OK,
        )

    # ── Private helpers ────────────────────────────────────────────────────

    def _build_report(self, project: Project) -> dict[str, Any]:
        """
        Aggregate task stats.  Imports Task locally to avoid a circular
        import at module level (tasks → projects → tasks).
        """
        from apps.tasks.models import Task
        from apps.tasks.repositories import TaskRepository

        task_repo = TaskRepository()
        tasks = task_repo.get_for_project(project)

        status_counts = {v: tasks.filter(status=v).count() for v, _ in Task.Status.choices}
        priority_counts = {v: tasks.filter(priority=v).count() for v, _ in Task.Priority.choices}

        overdue = tasks.filter(
            due_date__isnull=False,
            due_date__lt=timezone.now().date(),
            status__in=[Task.Status.TODO, Task.Status.IN_PROGRESS],
        ).count()

        return {
            "project_id": project.pk,
            "project_name": project.name,
            "total_tasks": tasks.count(),
            "completion_rate": project.completion_rate,
            "by_status": status_counts,
            "by_priority": priority_counts,
            "overdue_tasks": overdue,
            "member_count": project.member_count,
            "cache_ttl_seconds": REPORT_CACHE_TTL,
        }
