"""Admin registration for Task and Comment."""

from django.contrib import admin

from .models import Comment, Task


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0
    readonly_fields = ["author", "created_at"]


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ["title", "project", "assignee", "status", "priority", "due_date"]
    list_filter = ["status", "priority", "project"]
    search_fields = ["title", "description", "assignee__email"]
    raw_id_fields = ["project", "assignee"]
    inlines = [CommentInline]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ["task", "author", "created_at"]
    search_fields = ["body", "author__email"]
    raw_id_fields = ["task", "author"]
