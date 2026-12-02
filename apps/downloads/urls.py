from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import DownloadRequestViewSet, PublicationDownloadView

router = SimpleRouter()
router.register("download-requests", DownloadRequestViewSet, basename="download-request")

urlpatterns = [
    path("publications/<int:pk>/download/", PublicationDownloadView.as_view(), name="publication-download"),
    path("", include(router.urls)),
]