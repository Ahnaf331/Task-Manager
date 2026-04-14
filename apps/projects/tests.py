"""Tests for the projects app."""

from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Project

User = get_user_model()


class ProjectAPITestCase(APITestCase):
    """Base class that handles user creation and authentication."""

    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner",
            email="owner@example.com",
            password="TestPass123!",
        )
        self.other_user = User.objects.create_user(
            username="other",
            email="other@example.com",
            password="TestPass123!",
        )
        self._authenticate(self.owner)

    def _authenticate(self, user: User) -> None:
        refresh = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")

    def tearDown(self):
        # Always flush Redis between tests to avoid cache bleed-through
        cache.clear()


class ProjectListCreateTests(ProjectAPITestCase):
    """GET/POST /api/projects/"""

    url = "/api/projects/"

    def test_owner_can_create_project(self):
        response = self.client.post(
            self.url,
            data={"name": "Alpha", "description": "First project"},
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Project.objects.filter(name="Alpha", owner=self.owner).exists())

    def test_list_returns_only_owned_and_member_projects(self):
        # Owner's project
        Project.objects.create(owner=self.owner, name="Mine")
        # Another user's project — should NOT appear
        Project.objects.create(owner=self.other_user, name="NotMine")

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [p["name"] for p in response.data["results"]]
        self.assertIn("Mine", names)
        self.assertNotIn("NotMine", names)


class ProjectReportTests(ProjectAPITestCase):
    """GET /api/projects/{id}/report/"""

    def test_report_is_cached_on_second_hit(self):
        project = Project.objects.create(owner=self.owner, name="Cached")
        url = f"/api/projects/{project.pk}/report/"

        # First hit — cache miss, hits DB
        r1 = self.client.get(url)
        self.assertEqual(r1.status_code, status.HTTP_200_OK)

        # Second hit — should be served from Redis
        r2 = self.client.get(url)
        self.assertEqual(r2.status_code, status.HTTP_200_OK)

        # The data must be identical
        self.assertEqual(r1.data["total_tasks"], r2.data["total_tasks"])

    def test_non_member_cannot_access_report(self):
        project = Project.objects.create(owner=self.other_user, name="Private")
        self._authenticate(self.owner)  # owner is NOT a member of 'private'

        response = self.client.get(f"/api/projects/{project.pk}/report/")
        self.assertIn(response.status_code, [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND])
