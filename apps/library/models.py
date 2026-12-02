import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage
from django.core.validators import (
    FileExtensionValidator,
    MaxValueValidator,
    MinValueValidator,
)
from django.db import models
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver


# ---------- Yordamchi funksiyalar ----------

def private_storage():
    """Himoyalangan ombor: bu fayllar /media/ orqali ochiq berilmaydi"""
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


def _random_name(folder, filename):
    ext = Path(filename).suffix.lower()
    return f"{folder}/{uuid.uuid4().hex}{ext}"


def publication_file_path(instance, filename):
    return _random_name("publications", filename)


def cover_path(instance, filename):
    return _random_name("covers", filename)


def author_photo_path(instance, filename):
    return _random_name("authors", filename)


def validate_file_size(file):
    max_mb = settings.MAX_UPLOAD_SIZE_MB
    if file.size > max_mb * 1024 * 1024:
        raise ValidationError(f"Fayl hajmi {max_mb} MB dan oshmasligi kerak.")


# ---------- Tanlovlar ----------

class PublicationType(models.TextChoices):
    BOOK = "book", "Kitob"
    ARTICLE = "article", "Maqola"
    JOURNAL = "journal", "Jurnal"


class Language(models.TextChoices):
    UZ = "uz", "O'zbek"
    RU = "ru", "Rus"
    EN = "en", "Ingliz"
    OTHER = "other", "Boshqa"


# ---------- Modellar ----------

class Author(models.Model):
    full_name = models.CharField("F.I.Sh.", max_length=255)
    bio = models.TextField("Biografiya", blank=True)
    photo = models.ImageField("Rasm", upload_to=author_photo_path, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Muallif"
        verbose_name_plural = "Mualliflar"
        ordering = ["full_name"]

    def __str__(self):
        return self.full_name


class Category(models.Model):
    name = models.CharField("Nomi", max_length=100, unique=True)
    description = models.TextField("Tavsif", blank=True)

    class Meta:
        verbose_name = "Kategoriya"
        verbose_name_plural = "Kategoriyalar"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Publication(models.Model):
    type = models.CharField(
        "Turi", max_length=20, choices=PublicationType.choices,
        default=PublicationType.BOOK, db_index=True,
    )
    title = models.CharField("Sarlavha", max_length=255)
    description = models.TextField("Tavsif", blank=True)
    authors = models.ManyToManyField(
        Author, related_name="publications", blank=True, verbose_name="Mualliflar",
    )
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="publications", verbose_name="Kategoriya",
    )

    cover = models.ImageField("Muqova", upload_to=cover_path, blank=True)
    file = models.FileField(
        "Fayl",
        upload_to=publication_file_path,
        storage=private_storage,
        validators=[
            FileExtensionValidator(allowed_extensions=["pdf", "doc", "docx"]),
            validate_file_size,
        ],
    )
    file_size = models.PositiveBigIntegerField(
        "Hajmi (bayt)", default=0, editable=False)
    file_format = models.CharField(
        "Format", max_length=10, blank=True, editable=False)

    language = models.CharField(
        "Til", max_length=10, choices=Language.choices, default=Language.UZ)
    publisher = models.CharField("Nashriyot", max_length=255, blank=True)
    published_year = models.PositiveSmallIntegerField(
        "Nashr yili", null=True, blank=True,
        validators=[MinValueValidator(1000), MaxValueValidator(2100)],
    )
    pages = models.PositiveIntegerField(
        "Sahifalar soni", null=True, blank=True)

    is_published = models.BooleanField("Saytda ko'rinadi", default=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        editable=False, related_name="uploaded_publications", verbose_name="Yuklagan",
    )
    views_count = models.PositiveIntegerField(
        "Ko'rishlar", default=0, editable=False)
    downloads_count = models.PositiveIntegerField(
        "Yuklab olishlar", default=0, editable=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Nashr"
        verbose_name_plural = "Nashrlar"
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{PublicationType(self.type).label}] {self.title}"

    def save(self, *args, **kwargs):
        # fayl hajmi va formatini avtomatik yozib qo'yamiz
        if self.file:
            self.file_size = self.file.size
            self.file_format = Path(self.file.name).suffix.lower().lstrip(".")
        super().save(*args, **kwargs)


# ---------- Signallar: keraksiz fayllarni diskdan o'chirish ----------

@receiver(post_delete, sender=Publication)
def delete_files_on_delete(sender, instance, **kwargs):
    """Nashr o'chirilsa, uning fayli va muqovasi ham diskdan o'chadi"""
    if instance.file:
        instance.file.delete(save=False)
    if instance.cover:
        instance.cover.delete(save=False)


@receiver(pre_save, sender=Publication)
def delete_old_files_on_change(sender, instance, **kwargs):
    """Fayl yoki muqova almashtirilsa, eskisi diskdan o'chadi"""
    if not instance.pk:
        return
    try:
        old = Publication.objects.get(pk=instance.pk)
    except Publication.DoesNotExist:
        return
    for field in ("file", "cover"):
        old_file = getattr(old, field)
        new_file = getattr(instance, field)
        if old_file and old_file.name != new_file.name:
            old_file.delete(save=False)
