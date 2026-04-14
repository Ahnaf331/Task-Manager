"""
Views for the tasks app.

All business logic lives in apps/tasks/services.py.
Views are responsible for: HTTP method routing, permission enforcement,
calling the right service, and building the HTTP response.

OOP concepts demonstrated:
  - Mixin composition: TaskViewSet(SerializerByActionMixin, ModelViewSet)
  - Dependency injection: TaskRepository passed into get_queryset()
  - Single Responsibility: AssignTaskView does one thing — assign + notify
  - Encapsulation: the caller can't see that Celery is gone; the service
    now calls NotificationService directly (synchronously in dev,
    swappable to async in production)
"""

import logging

from django.shortcuts import get_object_or_404
from rest_framework import filters, status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.mixins import SerializerByActionMixin
from apps.core.permissions import IsOwnerOrReadOnly, IsProjectMember
from apps.projects.models import Project

from .models import Comment, Task
from .repositories import CommentRepository, TaskRepository
from .serializers import (
    AssignTaskSerializer,
    CommentSerializer,
    TaskCreateSerializer,
    TaskSerializer,
)
from .services import AddCommentService, AssignTaskService, CreateTaskService

logger = logging.getLogger(__name__)

_task_repo = TaskRepository()      # stateless singletons
_comment_repo = CommentRepository()


class TaskViewSet(SerializerByActionMixin, viewsets.ModelViewSet):
    """
    CRUD for tasks nested under a project.

    URL: /api/projects/{project_pk}/tasks/

    Inherits from SerializerByActionMixin (selects serializer by action name)
    and ModelViewSet (HTTP scaffolding).  The repository provides all queries;
    the service handles creation business logic.
    """

    permission_classes = [IsAuthenticated, IsProjectMember]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["title", "description"]
    ordering_fields = ["created_at", "due_date", "priority", "status"]

    serializer_action_map = {"create": TaskCreateSerializer}
    serializer_class = TaskSerializer

    def get_project(self) -> Project:
        """Retrieve and permission-check the parent project from the URL."""
        project = get_object_or_404(Project, pk=self.kwargs["project_pk"])
        self.check_object_permissions(self.request, project)
        return project

    def get_queryset(self):
        """Delegate to TaskRepository.filter_by() — no ORM in the view."""
        project = self.get_project()
        params = self.request.query_params
        return _task_repo.filter_by(
            project=project,
            status=params.get("status"),
            priority=params.get("priority"),
            search=params.get("search"),
        )

    def perform_create(self, serializer) -> None:
        """Route creation through CreateTaskService."""
        project = self.get_project()
        data = serializer.validated_data
        service = CreateTaskService(
            project=project,
            actor=self.request.user,
            title=data["title"],
            **{k: v for k, v in data.items() if k != "title"},
        )
        task = service.execute()
        serializer.instance = task


class AssignTaskView(APIView):
    """
    POST /api/tasks/{id}/assign/

    Uses AssignTaskService which:
      1. validates the assignee is active
      2. calls task.assign_to() (model instance method)
      3. sends a notification via the injected NotificationService
         (strategy pattern — swappable without touching this view)
    """

    permission_classes = [IsAuthenticated]

    def post(self, request: Request, pk: int) -> Response:
        task = get_object_or_404(Task, pk=pk)

        serializer = AssignTaskSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        assignee = serializer.validated_data["assignee_id"]

        service = AssignTaskService(
            task=task,
            assignee=assignee,
            actor=request.user,
        )
        updated_task = service.execute()

        return Response(
            {
                "success": True,
                "message": f"Task assigned to {assignee.email}.",
                "task": TaskSerializer(updated_task, context={"request": request}).data,
            },
            status=status.HTTP_200_OK,
        )


class CommentViewSet(SerializerByActionMixin, viewsets.ModelViewSet):
    """
    CRUD for comments nested under a task.

    URL: /api/tasks/{task_pk}/comments/
    """

    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]

    def get_task(self) -> Task:
        return get_object_or_404(Task, pk=self.kwargs["task_pk"])

    def get_queryset(self):
        return _comment_repo.get_for_task(self.get_task())

    def perform_create(self, serializer) -> None:
        """Route comment creation through AddCommentService."""
        task = self.get_task()
        service = AddCommentService(
            task=task,
            author=self.request.user,
            body=serializer.validated_data["body"],
        )
        comment = service.execute()
        serializer.instance = comment
