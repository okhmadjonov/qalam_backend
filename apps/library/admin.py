from django.contrib import admin

from .models import Author, Category, Publication


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ("id", "full_name", "created_at")
    search_fields = ("full_name",)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(Publication)
class PublicationAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "type", "category", "file_format", "is_published", "downloads_count", "created_at")
    list_filter = ("type", "is_published", "language", "category")
    search_fields = ("title", "description", "authors__full_name")
    filter_horizontal = ("authors",)
    readonly_fields = ("file_size", "file_format", "uploaded_by", "views_count", "downloads_count", "created_at", "updated_at")

    def save_model(self, request, obj, form, change):
        if not obj.uploaded_by_id:
            obj.uploaded_by = request.user
        super().save_model(request, obj, form, change)