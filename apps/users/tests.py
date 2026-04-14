"""Tests for the users app — registration and authentication."""

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class RegisterViewTests(APITestCase):
    """POST /api/auth/register/"""

    url = "/api/auth/register/"

    def _payload(self, **overrides) -> dict:
        base = {
            "username": "alice",
            "email": "alice@example.com",
            "password": "StrongPass123!",
            "password_confirm": "StrongPass123!",
        }
        base.update(overrides)
        return base

    def test_successful_registration_returns_201_and_tokens(self):
        response = self.client.post(self.url, data=self._payload())

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("tokens", response.data)
        self.assertIn("access", response.data["tokens"])
        self.assertIn("refresh", response.data["tokens"])
        self.assertTrue(User.objects.filter(email="alice@example.com").exists())

    def test_mismatched_passwords_returns_400(self):
        response = self.client.post(
            self.url,
            data=self._payload(password_confirm="WrongPass!"),
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_duplicate_email_returns_400(self):
        User.objects.create_user(
            username="existing",
            email="alice@example.com",
            password="SomePass123!",
        )
        response = self.client.post(self.url, data=self._payload())

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
