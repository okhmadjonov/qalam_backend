from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.library.models import Publication


class RequestStatus(models.TextChoices):
    PENDING = "pending", "Kutilmoqda"
    APPROVED = "approved", "Tasdiqlangan"
    REJECTED = "rejected", "Rad etilgan"


class DownloadRequest(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="download_requests", verbose_name="Foydalanuvchi",
    )
    publication = models.ForeignKey(
        Publication, on_delete=models.CASCADE,
        related_name="download_requests", verbose_name="Nashr",
    )
    status = models.CharField(
        "Holati", max_length=20, choices=RequestStatus.choices,
        default=RequestStatus.PENDING, db_index=True,
    )
    message = models.TextField("User izohi", blank=True)
    admin_comment = models.TextField("Admin izohi", blank=True)

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="reviewed_download_requests", verbose_name="Ko'rib chiqqan",
    )
    reviewed_at = models.DateTimeField("Ko'rib chiqilgan vaqt", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Yuklab olish so'rovi"
        verbose_name_plural = "Yuklab olish so'rovlari"
        ordering = ["-created_at"]
        constraints = [
            # bitta user + bitta nashr uchun faqat bitta faol (pending/approved) so'rov
            models.UniqueConstraint(
                fields=["user", "publication"],
                condition=Q(status__in=["pending", "approved"]),
                name="unique_active_download_request",
            ),
        ]

    def __str__(self):
        return f"{self.user} → {self.publication} ({self.status})"

    def approve(self, admin):
        self.status = RequestStatus.APPROVED
        self.reviewed_by = admin
        self.reviewed_at = timezone.now()
        self.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])

    def reject(self, admin, comment=""):
        self.status = RequestStatus.REJECTED
        self.admin_comment = comment
        self.reviewed_by = admin
        self.reviewed_at = timezone.now()
        self.save(update_fields=["status", "admin_comment", "reviewed_by", "reviewed_at", "updated_at"])