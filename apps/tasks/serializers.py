"""Serializers for Task and Comment models."""

from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.users.serializers import UserSerializer

from .models import Comment, Task

User = get_user_model()


class CommentSerializer(serializers.ModelSerializer):
    """Read + create comments on a task."""

    author = UserSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ["id", "author", "body", "created_at", "updated_at"]
        read_only_fields = ["id", "author", "created_at", "updated_at"]

    def create(self, validated_data: dict) -> Comment:
        validated_data["author"] = self.context["request"].user
        return super().create(validated_data)


class TaskSerializer(serializers.ModelSerializer):
    """
    Full task representation — used in list and retrieve.

    `assignee` is shown as a nested object on read but accepts a user ID
    on write through `assignee_id`.
    """

    assignee = UserSerializer(read_only=True)
    assignee_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source="assignee",
        write_only=True,
        required=False,
        allow_null=True,
    )
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    priority_display = serializers.CharField(source="get_priority_display", read_only=True)
    comment_count = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            "id",
            "title",
            "description",
            "assignee",
            "assignee_id",
            "status",
            "status_display",
            "priority",
            "priority_display",
            "due_date",
            "comment_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_comment_count(self, obj: Task) -> int:
        return obj.comments.count()


class TaskCreateSerializer(serializers.ModelSerializer):
    """Minimal serializer for task creation — project is set by the view."""

    class Meta:
        model = Task
        fields = [
            "id",
            "title",
            "description",
            "assignee",
            "status",
            "priority",
            "due_date",
        ]
        read_only_fields = ["id"]


class AssignTaskSerializer(serializers.Serializer):
    """Validates the body of POST /api/tasks/{id}/assign/."""

    assignee_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        help_text="ID of the user to assign this task to.",
    )
