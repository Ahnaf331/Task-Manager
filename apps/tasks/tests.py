"""Tests for the tasks app — CRUD and assignment."""

from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from apps.projects.models import Project

from .models import Task

User = get_user_model()


class TaskAPITestCase(APITestCase):
    """Base setup shared between task test cases."""

    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner",
            email="owner@example.com",
            password="TestPass123!",
        )
        self.member = User.objects.create_user(
            username="member",
            email="member@example.com",
            password="TestPass123!",
        )
        self.project = Project.objects.create(owner=self.owner, name="Test Project")
        self.project.members.add(self.member)
        self._authenticate(self.owner)

    def _authenticate(self, user: User) -> None:
        refresh = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")

    def _tasks_url(self) -> str:
        return f"/api/projects/{self.project.pk}/tasks/"

    def _task_url(self, task_id: int) -> str:
        return f"/api/projects/{self.project.pk}/tasks/{task_id}/"


class TaskCRUDTests(TaskAPITestCase):
    """Test task creation, listing, update, and deletion."""

    def test_create_task_returns_201(self):
        response = self.client.post(
            self._tasks_url(),
            data={"title": "Fix login bug", "priority": "high"},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Task.objects.filter(title="Fix login bug").exists())

    def test_list_tasks_returns_only_project_tasks(self):
        Task.objects.create(project=self.project, title="Task A")
        other_project = Project.objects.create(owner=self.owner, name="Other")
        Task.objects.create(project=other_project, title="Task B")

        response = self.client.get(self._tasks_url())

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        titles = [t["title"] for t in response.data["results"]]
        self.assertIn("Task A", titles)
        self.assertNotIn("Task B", titles)

    def test_filter_tasks_by_status(self):
        Task.objects.create(project=self.project, title="Done task", status=Task.Status.DONE)
        Task.objects.create(project=self.project, title="Todo task", status=Task.Status.TODO)

        response = self.client.get(self._tasks_url() + "?status=done")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        titles = [t["title"] for t in response.data["results"]]
        self.assertIn("Done task", titles)
        self.assertNotIn("Todo task", titles)


class AssignTaskTests(TaskAPITestCase):
    """POST /api/tasks/{id}/assign/"""

    def test_assigning_a_task_queues_celery_email(self):
        task = Task.objects.create(project=self.project, title="Write tests")

        # Patch the Celery task so we don't need a real broker
        with patch("apps.tasks.views.send_task_assignment_email.delay") as mock_delay:
            response = self.client.post(
                f"/api/tasks/{task.pk}/assign/",
                data={"assignee_id": self.member.pk},
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["success"])
        mock_delay.assert_called_once_with(task.pk, self.member.pk)

        task.refresh_from_db()
        self.assertEqual(task.assignee, self.member)

    def test_assigning_with_invalid_user_returns_400(self):
        task = Task.objects.create(project=self.project, title="Another task")

        response = self.client.post(
            f"/api/tasks/{task.pk}/assign/",
            data={"assignee_id": 999999},  # non-existent user
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
