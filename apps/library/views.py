from django.db.models import Count, F, Q
from rest_framework import viewsets
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.accounts.permissions import IsContentManagerOrReadOnly

from .models import Author, Category, Publication
from .serializers import (
    AuthorSerializer,
    CategorySerializer,
    PublicationDetailSerializer,
    PublicationListSerializer,
    PublicationWriteSerializer,
)

# faqat saytda ko'rinadigan nashrlarni sanaymiz
published_count = Count("publications", filter=Q(
    publications__is_published=True), distinct=True)

FILE_PARSERS = [MultiPartParser, FormParser, JSONParser]


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.annotate(publications_count=published_count)
    serializer_class = CategorySerializer
    permission_classes = [IsContentManagerOrReadOnly]
    pagination_class = None          # kategoriyalar kam, hammasi birdan qaytadi
    search_fields = ["name"]


class AuthorViewSet(viewsets.ModelViewSet):
    queryset = Author.objects.annotate(publications_count=published_count)
    serializer_class = AuthorSerializer
    permission_classes = [IsContentManagerOrReadOnly]
    parser_classes = FILE_PARSERS
    search_fields = ["full_name"]
    ordering_fields = ["full_name", "created_at", "publications_count"]


class PublicationViewSet(viewsets.ModelViewSet):
    queryset = Publication.objects.all()
    permission_classes = [IsContentManagerOrReadOnly]
    parser_classes = FILE_PARSERS
    filterset_fields = {
        "type": ["exact"],
        "category": ["exact"],
        "authors": ["exact"],
        "language": ["exact"],
        "published_year": ["exact", "gte", "lte"],
        "is_published": ["exact"],
    }
    search_fields = ["title", "description", "publisher", "authors__full_name"]
    ordering_fields = ["created_at", "published_year",
                       "title", "views_count", "downloads_count"]

    def get_queryset(self):
        qs = Publication.objects.select_related(
            "category").prefetch_related("authors")
        user = self.request.user
        # oddiy user va mehmon faqat saytga chiqarilgan nashrlarni ko'radi
        if not getattr(user, "can_manage_content", False):
            qs = qs.filter(is_published=True)
        return qs

    def get_serializer_class(self):
        if self.action == "list":
            return PublicationListSerializer
        if self.action == "retrieve":
            return PublicationDetailSerializer
        return PublicationWriteSerializer

    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        # ko'rishlar sonini bittaga oshiramiz
        Publication.objects.filter(pk=instance.pk).update(
            views_count=F("views_count") + 1)
        instance.refresh_from_db(fields=["views_count"])
        return Response(self.get_serializer(instance).data)
