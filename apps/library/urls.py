from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import AuthorViewSet, CategoryViewSet, PublicationViewSet

router = SimpleRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("authors", AuthorViewSet, basename="author")
router.register("publications", PublicationViewSet, basename="publication")

urlpatterns = [
    path("", include(router.urls)),
]
