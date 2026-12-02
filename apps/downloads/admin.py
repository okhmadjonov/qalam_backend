from django.contrib import admin

from .models import DownloadRequest, RequestStatus


@admin.register(DownloadRequest)
class DownloadRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "publication", "status", "reviewed_by", "created_at")
    list_filter = ("status",)
    search_fields = ("user__username", "user__email", "publication__title")
    readonly_fields = ("reviewed_by", "reviewed_at", "created_at", "updated_at")
    actions = ["approve_selected", "reject_selected"]

    @admin.action(description="Tanlanganlarni tasdiqlash")
    def approve_selected(self, request, queryset):
        for obj in queryset.filter(status=RequestStatus.PENDING):
            obj.approve(request.user)

    @admin.action(description="Tanlanganlarni rad etish")
    def reject_selected(self, request, queryset):
        for obj in queryset.filter(status=RequestStatus.PENDING):
            obj.reject(request.user)