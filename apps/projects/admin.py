"""Admin registration for the projects app."""

from django.contrib import admin

from .models import Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ["name", "owner", "member_count", "created_at"]
    search_fields = ["name", "owner__email"]
    filter_horizontal = ["members"]
    raw_id_fields = ["owner"]
