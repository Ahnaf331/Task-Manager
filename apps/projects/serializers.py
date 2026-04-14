"""Serializers for the projects app."""

from rest_framework import serializers

from apps.users.serializers import UserSerializer

from .models import Project


class ProjectSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer used in list views.

    Shows the owner's email and member count without loading the full
    member queryset — important for performance on large lists.
    """

    owner = UserSerializer(read_only=True)
    member_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Project
        fields = [
            "id",
            "name",
            "description",
            "owner",
            "member_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "owner", "created_at", "updated_at"]


class ProjectDetailSerializer(ProjectSerializer):
    """
    Full serializer used in retrieve/update views.

    Includes the complete member list so the client can render a team panel.
    """

    members = UserSerializer(many=True, read_only=True)

    class Meta(ProjectSerializer.Meta):
        fields = ProjectSerializer.Meta.fields + ["members"]


class ProjectCreateSerializer(serializers.ModelSerializer):
    """Handles project creation — owner is set from the request user."""

    class Meta:
        model = Project
        fields = ["id", "name", "description"]
        read_only_fields = ["id"]

    def create(self, validated_data: dict) -> Project:
        owner = self.context["request"].user
        project = Project.objects.create(owner=owner, **validated_data)
        return project
