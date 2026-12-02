from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.downloads.models import DownloadRequest

from .models import Author, Category, Publication
# ---------- Muallif ----------


class AuthorShortSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ("id", "full_name")


class AuthorSerializer(serializers.ModelSerializer):
    publications_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Author
        fields = ("id", "full_name", "bio", "photo",
                  "publications_count", "created_at")
        read_only_fields = ("id", "created_at")


# ---------- Kategoriya ----------

class CategoryShortSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name")


class CategorySerializer(serializers.ModelSerializer):
    publications_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ("id", "name", "description", "publications_count")
        read_only_fields = ("id",)


# ---------- Nashr ----------

class PublicationListSerializer(serializers.ModelSerializer):
    """Ro'yxat sahifasi uchun: kartochkada kerakli qisqa ma'lumot"""

    type_display = serializers.CharField(
        source="get_type_display", read_only=True)
    authors = AuthorShortSerializer(many=True, read_only=True)
    category = CategoryShortSerializer(read_only=True)

    class Meta:
        model = Publication
        fields = (
            "id", "type", "type_display", "title", "cover", "authors", "category",
            "language", "published_year", "file_format", "file_size",
            "views_count", "downloads_count", "created_at",
        )


class PublicationDetailSerializer(PublicationListSerializer):
    """Detail sahifa uchun: to'liq ma'lumot (lekin fayl linkisiz)"""

    download_status = serializers.SerializerMethodField()

    class Meta(PublicationListSerializer.Meta):
        fields = PublicationListSerializer.Meta.fields + (
            "description", "publisher", "pages", "is_published", "updated_at",
            "download_status",
        )

    @extend_schema_field(
        serializers.ChoiceField(
            choices=["login_required", "staff", "none",
                     "pending", "approved", "rejected"]
        )
    )
    def get_download_status(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)

        if not user or not user.is_authenticated:
            return "login_required"      # front: "Yuklab olish uchun tizimga kiring"
        if getattr(user, "can_manage_content", False):
            return "staff"               # front: to'g'ridan-to'g'ri "Yuklab olish" tugmasi

        last = (
            DownloadRequest.objects.filter(user=user, publication=obj)
            .order_by("-created_at")
            .first()
        )
        return last.status if last else "none"


class PublicationWriteSerializer(serializers.ModelSerializer):
    """Superadmin va operator nashr qo'shishi/tahrirlashi uchun"""

    class Meta:
        model = Publication
        fields = (
            "id", "type", "title", "description", "authors", "category",
            "cover", "file", "language", "publisher", "published_year",
            "pages", "is_published",
        )
        extra_kwargs = {"file": {"write_only": True}}

    def to_representation(self, instance):
        # saqlagandan keyin javobni detail ko'rinishida qaytaramiz
        return PublicationDetailSerializer(instance, context=self.context).data
