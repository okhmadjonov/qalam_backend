from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class Role(models.TextChoices):
    SUPERADMIN = "superadmin", "Superadmin"
    OPERATOR = "operator", "Operator"
    USER = "user", "User"


class CustomUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        # createsuperuser orqali yaratilgan odam avtomatik superadmin bo'ladi
        extra_fields.setdefault("role", Role.SUPERADMIN)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    email = models.EmailField("email", unique=True)
    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.USER)
    phone = models.CharField(max_length=20, blank=True)

    # USERNAME_FIELD ni yozmaymiz, default "username" bo'lib qoladi
    REQUIRED_FIELDS = ["email"]   # createsuperuser email'ni ham so'raydi

    objects = CustomUserManager()

    class Meta:
        verbose_name = "Foydalanuvchi"
        verbose_name_plural = "Foydalanuvchilar"
        ordering = ["-date_joined"]

    def __str__(self):
        return self.username

    @property
    def is_superadmin(self):
        return self.role == Role.SUPERADMIN

    @property
    def is_operator(self):
        return self.role == Role.OPERATOR

    @property
    def can_manage_content(self):
        """Kitob, maqola va jurnal yuklay oladimi"""
        return self.role in (Role.SUPERADMIN, Role.OPERATOR)

    def save(self, *args, **kwargs):
        # Django /admin/ paneliga faqat superadmin rolidagilar kira oladi
        is_super = self.role == Role.SUPERADMIN
        self.is_staff = is_super
        self.is_superuser = is_super
        super().save(*args, **kwargs)
