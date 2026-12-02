from datetime import timedelta
from pathlib import Path

from decouple import Csv, config

BASE_DIR = Path(__file__).resolve().parent.parent

# --- Asosiy sozlamalar (.env dan o'qiladi) ---
SECRET_KEY = config("SECRET_KEY")
DEBUG = config("DEBUG", default=False, cast=bool)
ALLOWED_HOSTS = config(
    "ALLOWED_HOSTS", default="127.0.0.1,localhost", cast=Csv())

# --- Ilovalar ---
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "django_filters",
    "drf_spectacular",
]

LOCAL_APPS = [
    "apps.accounts",
    "apps.library",
    "apps.downloads",
    "apps.dashboard",

]
INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# --- Ma'lumotlar bazasi (PostgreSQL) ---
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("DB_NAME"),
        "USER": config("DB_USER"),
        "PASSWORD": config("DB_PASSWORD"),
        "HOST": config("DB_HOST", default="localhost"),
        "PORT": config("DB_PORT", default="5432"),
    }
}

# --- Parol tekshiruvlari ---
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --- Til va vaqt ---
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True

# --- Static va media fayllar ---
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
# Himoyalangan fayllar (kitob, maqola, jurnal). Bu papka ochiq URL orqali berilmaydi
PRIVATE_MEDIA_ROOT = BASE_DIR / "private_media"
MAX_UPLOAD_SIZE_MB = config("MAX_UPLOAD_SIZE_MB", default=50, cast=int)

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "accounts.User"

# --- Django REST Framework ---
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ),
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_PAGINATION_CLASS": "config.pagination.StandardPagination",
    "PAGE_SIZE": 12,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # login/register'ga parol tanlash (brute-force) hujumidan himoya
    "DEFAULT_THROTTLE_RATES": {
        "login": "10/min",
        "register": "5/min",
    },
}

# --- JWT (access_token / refresh_token) ---
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=config("ACCESS_TOKEN_MINUTES", default=30, cast=int)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=config("REFRESH_TOKEN_DAYS", default=7, cast=int)),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# --- CORS (React front va admin uchun) ---
CORS_ALLOWED_ORIGINS = config("CORS_ALLOWED_ORIGINS", default="", cast=Csv())
CORS_ALLOW_CREDENTIALS = True   # front cookie yubora/qabul qila olishi uchun

# --- Refresh token cookie (httpOnly) ---
AUTH_COOKIE_REFRESH_NAME = "refresh_token"
# cookie faqat auth manzillariga yuboriladi
AUTH_COOKIE_PATH = "/api/v1/auth/"
AUTH_COOKIE_SAMESITE = "Lax"
AUTH_COOKIE_SECURE = config("AUTH_COOKIE_SECURE", default=not DEBUG, cast=bool)

# --- Swagger (API hujjati) ---
SPECTACULAR_SETTINGS = {
    "TITLE": "Qalam API",
    "DESCRIPTION": "Kitoblar, maqolalar va jurnallar kutubxonasi API",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,

    # /api/v1/ dan keyingi qism guruh nomi bo'ladi: auth, users, publications ...
    "SCHEMA_PATH_PREFIX": r"/api/v[0-9]+",

    # fayl yuklash formalari Swagger'da to'g'ri ko'rinishi uchun
    "COMPONENT_SPLIT_REQUEST": True,

    # bloklar tartibi va tavsifi
    "TAGS": [
        {"name": "auth", "description": "Ro'yxatdan o'tish, login, token, profil"},
        {"name": "users",
            "description": "Userlar va operatorlarni boshqarish (faqat superadmin)"},
        {"name": "categories", "description": "Kategoriyalar"},
        {"name": "authors", "description": "Mualliflar"},
        {"name": "publications", "description": "Kitoblar, maqolalar, jurnallar"},
        {"name": "download-requests", "description": "Yuklab olish so'rovlari"},
        {"name": "dashboard", "description": "Admin panel statistikasi"},
    ],

    "SWAGGER_UI_SETTINGS": {
        "persistAuthorization": True,   # sahifa yangilansa ham token saqlanib qoladi
        "filter": True,                 # tepada endpointlarni qidirish maydoni
        "docExpansion": "none",         # bloklar yopiq holda ochiladi
    },
}
