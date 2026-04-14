"""Custom user model extending Django's AbstractUser."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    TaskFlow user.

    Extends the default Django user with a bio and optional avatar.
    Using email as the primary identifier while keeping username for
    backwards compatibility with Django's admin and auth backends.
    """

    email = models.EmailField(unique=True)
    bio = models.TextField(blank=True, default="")
    avatar = models.ImageField(upload_to="avatars/", null=True, blank=True)

    # Make email the login field instead of username
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"
        ordering = ["email"]

    def __str__(self) -> str:
        return self.email

    @property
    def full_name(self) -> str:
        """Return the user's full name or their email as a fallback."""
        return self.get_full_name() or self.email
