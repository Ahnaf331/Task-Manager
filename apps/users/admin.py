"""Admin registration for the users app."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Extends the built-in UserAdmin with TaskFlow-specific fields."""

    list_display = ["email", "username", "is_staff", "is_active", "date_joined"]
    search_fields = ["email", "username"]
    ordering = ["email"]

    fieldsets = BaseUserAdmin.fieldsets + (  # type: ignore[operator]
        ("Profile", {"fields": ("bio", "avatar")}),
    )
