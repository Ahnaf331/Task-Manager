"""
User service classes.

OOP concepts demonstrated:
  - Inheritance from BaseService
  - Encapsulation of registration logic (hashing, token issuance)
"""

from __future__ import annotations

from typing import Any

from django.contrib.auth import get_user_model
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.services import BaseService

User = get_user_model()


class RegisterUserService(BaseService[dict]):
    """
    Registers a new user and returns { user, tokens }.

    The view hands off validated serializer data; this service applies
    the business rules (unique email check, password hash) and issues
    a JWT token pair so the caller doesn't need a second login request.
    """

    def __init__(self, username: str, email: str, password: str) -> None:
        self.username = username
        self.email = email.lower().strip()
        self.password = password

    def _validate(self) -> None:
        if User.objects.filter(email=self.email).exists():
            raise ValidationError({"email": "A user with this email already exists."})

    def _run(self, **kwargs: Any) -> dict:
        user = User.objects.create_user(
            username=self.username,
            email=self.email,
            password=self.password,
        )
        refresh = RefreshToken.for_user(user)
        return {
            "user": user,
            "tokens": {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
        }
