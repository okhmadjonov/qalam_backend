from django.db.models import F
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils.text import get_valid_filename
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsSuperAdmin
from apps.library.models import Publication

from .models import DownloadRequest, RequestStatus
from .serializers import DownloadRequestSerializer, RejectSerializer


class DownloadRequestViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """
    User: o'z so'rovlarini ko'radi, yangi so'rov yuboradi, kutilayotganini bekor qiladi.
    Superadmin: hamma so'rovlarni ko'radi, tasdiqlaydi yoki rad etadi.
    """

    queryset = DownloadRequest.objects.all()
    serializer_class = DownloadRequestSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["status", "publication", "user"]
    search_fields = ["publication__title", "user__username", "user__email"]
    ordering_fields = ["created_at", "reviewed_at"]

    def get_queryset(self):
        # Swagger sxemasini yaratish paytida haqiqiy user bo'lmaydi
        if getattr(self, "swagger_fake_view", False):
            return DownloadRequest.objects.none()

        qs = DownloadRequest.objects.select_related(
            "user", "publication", "reviewed_by")
        if getattr(self.request.user, "is_superadmin", False):
            return qs
        return qs.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        is_superadmin = getattr(self.request.user, "is_superadmin", False)
        if not is_superadmin and instance.status != RequestStatus.PENDING:
            raise ValidationError(
                {"detail": "Faqat kutilayotgan so'rovni bekor qilish mumkin."})
        instance.delete()

    @extend_schema(request=None, responses=DownloadRequestSerializer)
    @action(detail=True, methods=["post"], permission_classes=[IsSuperAdmin])
    def approve(self, request, pk=None):
        obj = self.get_object()
        if obj.status != RequestStatus.PENDING:
            return Response(
                {"detail": "Faqat kutilayotgan so'rovni tasdiqlash mumkin."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        obj.approve(request.user)
        return Response(self.get_serializer(obj).data)

    @extend_schema(request=RejectSerializer, responses=DownloadRequestSerializer)
    @action(detail=True, methods=["post"], permission_classes=[IsSuperAdmin])
    def reject(self, request, pk=None):
        obj = self.get_object()
        if obj.status != RequestStatus.PENDING:
            return Response(
                {"detail": "Faqat kutilayotgan so'rovni rad etish mumkin."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = RejectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj.reject(request.user, serializer.validated_data.get(
            "admin_comment", ""))
        return Response(self.get_serializer(obj).data)


class PublicationDownloadView(APIView):
    """Faylni yuklab olish: ruxsat tekshirilgandan keyingina beriladi"""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["publications"],
        responses={200: OpenApiResponse(
            response=OpenApiTypes.BINARY, description="Fayl")},
    )
    def get(self, request, pk):
        user = request.user
        is_staff = getattr(user, "can_manage_content", False)

        if is_staff:
            publication = get_object_or_404(Publication, pk=pk)
        else:
            publication = get_object_or_404(
                Publication, pk=pk, is_published=True)
            has_access = DownloadRequest.objects.filter(
                user=user, publication=publication, status=RequestStatus.APPROVED
            ).exists()
            if not has_access:
                raise PermissionDenied(
                    "Bu faylni yuklab olishga ruxsat yo'q. Avval so'rov yuboring va tasdiqlanishini kuting."
                )

        if not publication.file:
            raise Http404("Fayl topilmadi.")

        Publication.objects.filter(pk=pk).update(
            downloads_count=F("downloads_count") + 1)

        filename = get_valid_filename(
            f"{publication.title}.{publication.file_format}")
        return FileResponse(publication.file.open("rb"), as_attachment=True, filename=filename)
