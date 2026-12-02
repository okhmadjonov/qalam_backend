from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import Role


def _role(request):
    """Kirgan userning rolini qaytaradi, kirmagan bo'lsa None"""
    user = request.user
    if not user or not user.is_authenticated:
        return None
    return getattr(user, "role", None)


class IsSuperAdmin(BasePermission):
    message = "Bu amal faqat superadmin uchun ruxsat etilgan."

    def has_permission(self, request, view):
        return _role(request) == Role.SUPERADMIN


class IsContentManager(BasePermission):
    """Superadmin yoki operator"""

    message = "Bu amal faqat superadmin yoki operator uchun ruxsat etilgan."

    def has_permission(self, request, view):
        return _role(request) in (Role.SUPERADMIN, Role.OPERATOR)


class IsContentManagerOrReadOnly(BasePermission):
    """Ko'rish hamma uchun, qo'shish/o'zgartirish/o'chirish faqat superadmin va operatorga"""

    message = "Kontentni faqat superadmin yoki operator o'zgartira oladi."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:   # GET, HEAD, OPTIONS
            return True
        return _role(request) in (Role.SUPERADMIN, Role.OPERATOR)