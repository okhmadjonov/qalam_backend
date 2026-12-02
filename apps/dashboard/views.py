from datetime import timedelta

from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role, User
from apps.accounts.permissions import IsContentManager
from apps.downloads.models import DownloadRequest, RequestStatus
from apps.library.models import Author, Category, Publication, PublicationType


def count_by(queryset, field, choices):
    """Masalan: {"book": 12, "article": 5, "journal": 0}. Bo'sh qiymatlar 0 bo'ladi"""
    rows = queryset.values(field).annotate(count=Count("id")).order_by()
    counts = {row[field]: row["count"] for row in rows}
    return {choice: counts.get(choice, 0) for choice in choices}


class DashboardStatsView(APIView):
    permission_classes = [IsContentManager]

    @extend_schema(tags=["dashboard"], responses=OpenApiTypes.OBJECT)
    def get(self, request):
        today = timezone.localdate()
        month_ago = timezone.now() - timedelta(days=30)

        # --- Userlar ---
        users = {
            "total": User.objects.count(),
            "new_last_30_days": User.objects.filter(date_joined__gte=month_ago).count(),
            "by_role": count_by(User.objects.all(), "role", Role.values),
        }

        # --- Nashrlar ---
        pub_totals = Publication.objects.aggregate(
            total=Count("id"),
            published=Count("id", filter=Q(is_published=True)),
            views=Sum("views_count"),
            downloads=Sum("downloads_count"),
        )
        publications = {
            "total": pub_totals["total"],
            "published": pub_totals["published"],
            "hidden": pub_totals["total"] - pub_totals["published"],
            "total_views": pub_totals["views"] or 0,
            "total_downloads": pub_totals["downloads"] or 0,
            "by_type": count_by(Publication.objects.all(), "type", PublicationType.values),
            "top_downloaded": list(
                Publication.objects.order_by("-downloads_count")
                .values("id", "title", "type", "downloads_count", "views_count")[:5]
            ),
        }

        # --- So'rovlar ---
        week_start = today - timedelta(days=6)
        daily_rows = (
            DownloadRequest.objects.filter(created_at__date__gte=week_start)
            .annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(count=Count("id"))
            .order_by("day")
        )
        daily_map = {row["day"]: row["count"] for row in daily_rows}
        last_7_days = [
            {
                "date": (week_start + timedelta(days=i)).isoformat(),
                "count": daily_map.get(week_start + timedelta(days=i), 0),
            }
            for i in range(7)
        ]

        download_requests = {
            "by_status": count_by(DownloadRequest.objects.all(), "status", RequestStatus.values),
            "last_7_days": last_7_days,
            "latest_pending": list(
                DownloadRequest.objects.filter(status=RequestStatus.PENDING)
                .order_by("-created_at")
                .values("id", "user__username", "publication__id", "publication__title", "created_at")[:5]
            ),
        }

        return Response(
            {
                "users": users,
                "publications": publications,
                "authors_count": Author.objects.count(),
                "categories_count": Category.objects.count(),
                "download_requests": download_requests,
            }
        )