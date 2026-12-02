from rest_framework import serializers

from apps.accounts.models import User
from apps.library.models import Publication

from .models import DownloadRequest, RequestStatus


class RequestUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "email", "first_name", "last_name")


class DownloadRequestSerializer(serializers.ModelSerializer):
    user = RequestUserSerializer(read_only=True)
    publication = serializers.PrimaryKeyRelatedField(
        queryset=Publication.objects.filter(is_published=True)
    )
    publication_title = serializers.CharField(
        source="publication.title", read_only=True)
    status_display = serializers.CharField(
        source="get_status_display", read_only=True)
    reviewed_by = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = DownloadRequest
        fields = (
            "id", "user", "publication", "publication_title", "status", "status_display",
            "message", "admin_comment", "reviewed_by", "reviewed_at", "created_at",
        )
        read_only_fields = ("status", "admin_comment",
                            "reviewed_at", "created_at")

    def validate(self, attrs):
        user = self.context["request"].user

        if getattr(user, "can_manage_content", False):
            raise serializers.ValidationError(
                "Superadmin va operator fayllarni so'rovsiz yuklab oladi."
            )

        exists = DownloadRequest.objects.filter(
            user=user,
            publication=attrs["publication"],
            status__in=[RequestStatus.PENDING, RequestStatus.APPROVED],
        ).exists()
        if exists:
            raise serializers.ValidationError(
                {"publication":
                    "Bu nashr uchun so'rovingiz allaqachon mavjud (kutilmoqda yoki tasdiqlangan)."}
            )
        return attrs


class RejectSerializer(serializers.Serializer):
    admin_comment = serializers.CharField(required=False, allow_blank=True)
