"""
Django settings for the PNG Digicast Media portal.

Configuration is read from environment variables (and an optional .env file in
the project root). SQLite is used by default; set DATABASE_URL for PostgreSQL.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_env_file(path):
    """Minimal .env loader so the project has no extra dependency for it."""
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_env_file(BASE_DIR / ".env")


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name, default=""):
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------
DEBUG = env_bool("DJANGO_DEBUG", True)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "dev-only-insecure-key-change-me-in-production"
    else:
        raise RuntimeError("DJANGO_SECRET_KEY must be set when DJANGO_DEBUG is false.")

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS", "")

# Render sets RENDER_EXTERNAL_HOSTNAME (e.g. pngdm-web.onrender.com) on every web service.
RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_EXTERNAL_HOSTNAME}")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "whitenoise.runserver_nostatic",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "django.contrib.humanize",
    "newsroom.apps.NewsroomConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.gzip.GZipMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "digicast_portal.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "newsroom.context_processors.site_context",
            ],
        },
    },
]

WSGI_APPLICATION = "digicast_portal.wsgi.application"
ASGI_APPLICATION = "digicast_portal.asgi.application"

# ---------------------------------------------------------------------------
# Database — SQLite for development, PostgreSQL via DATABASE_URL in production
# ---------------------------------------------------------------------------
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
if DATABASE_URL:
    import dj_database_url

    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=int(os.environ.get("DB_CONN_MAX_AGE", "600")),
            conn_health_checks=True,
        )
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------------------
# Locale — Lae, Morobe Province (UTC+10, no daylight saving)
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-au"
TIME_ZONE = "Pacific/Port_Moresby"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static & media
# ---------------------------------------------------------------------------
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = Path(os.environ.get("DJANGO_MEDIA_ROOT", BASE_DIR / "media"))
# Serve uploaded media through Django when no web server/CDN sits in front.
SERVE_MEDIA = env_bool("DJANGO_SERVE_MEDIA", DEBUG)

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        )
    },
}
WHITENOISE_MAX_AGE = 31536000 if not DEBUG else 0

# Upload limits (bytes)
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 12 * 1024 * 1024

# WebP compression settings used by newsroom.utils
WEBP_QUALITY = int(os.environ.get("WEBP_QUALITY", "75"))
WEBP_MAX_WIDTH_ARTICLE = int(os.environ.get("WEBP_MAX_WIDTH_ARTICLE", "1280"))
WEBP_MAX_WIDTH_BANNER = int(os.environ.get("WEBP_MAX_WIDTH_BANNER", "970"))

# ---------------------------------------------------------------------------
# Email — inquiry and tip notifications to the newsroom inbox
# ---------------------------------------------------------------------------
EMAIL_BACKEND = os.environ.get("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = os.environ.get("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "PNG Digicast Media <pngdigicastmedia@gmail.com>")
NEWSROOM_NOTIFY_EMAIL = os.environ.get("NEWSROOM_NOTIFY_EMAIL", "pngdigicastmedia@gmail.com")

# ---------------------------------------------------------------------------
# Site identity (used by context processor, templates, share links, seed data)
# ---------------------------------------------------------------------------
SITE_NAME = "PNG Digicast Media"
SITE_PHONE_DISPLAY = os.environ.get("SITE_PHONE_DISPLAY", "+675 7352 7907")
SITE_PHONE_TEL = os.environ.get("SITE_PHONE_TEL", "+67573527907")
SITE_WHATSAPP_NUMBER = os.environ.get("SITE_WHATSAPP_NUMBER", "67573527907")
SITE_EMAIL = os.environ.get("SITE_EMAIL", "pngdigicastmedia@gmail.com")
SITE_FACEBOOK_URL = os.environ.get("SITE_FACEBOOK_URL", "https://www.facebook.com/")
SITE_YOUTUBE_URL = os.environ.get("SITE_YOUTUBE_URL", "https://www.youtube.com/")
SITE_BASE_URL = os.environ.get("SITE_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

# ---------------------------------------------------------------------------
# Security (production)
# ---------------------------------------------------------------------------
X_FRAME_OPTIONS = "SAMEORIGIN"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", True)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "0"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("DJANGO_HSTS_INCLUDE_SUBDOMAINS", False)
    SECURE_HSTS_PRELOAD = env_bool("DJANGO_HSTS_PRELOAD", False)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": os.environ.get("DJANGO_LOG_LEVEL", "INFO")},
}

# ---------------------------------------------------------------------------
# User accounts
# ---------------------------------------------------------------------------
LOGIN_URL = "newsroom:login"
LOGIN_REDIRECT_URL = "newsroom:account"
LOGOUT_REDIRECT_URL = "newsroom:home"
ALLOW_PUBLIC_SIGNUP = env_bool("ALLOW_PUBLIC_SIGNUP", True)

# ---------------------------------------------------------------------------
# YouTube channel (live stream + video library)
# ---------------------------------------------------------------------------
# Channel ID starts with "UC". Find it at youtube.com/account_advanced.
YOUTUBE_CHANNEL_ID = os.environ.get("YOUTUBE_CHANNEL_ID", "").strip()
# Optional: only needed for `sync_youtube --all` (full upload history).
YOUTUBE_API_KEY = os.environ.get("YOUTUBE_API_KEY", "").strip()
# Re-sync the latest videos at most this often, triggered by visits. 0 = off (use cron instead).
YOUTUBE_AUTO_SYNC_MINUTES = int(os.environ.get("YOUTUBE_AUTO_SYNC_MINUTES", "30"))

# ---------------------------------------------------------------------------
# Main navigation — order of the scrollable category bar.
# type: "home" | "category" (needs slug) | "page" (needs url name) | "url" (needs url)
# Category items are skipped automatically if that category doesn't exist.
# ---------------------------------------------------------------------------
NAV_LAYOUT = [
    {"type": "home", "label": "Top News"},
    {"type": "category", "slug": "lae-morobe"},
    {"type": "category", "slug": "png-national"},
    {"type": "page", "name": "newsroom:regional", "label": "Regions"},
    {"type": "page", "name": "newsroom:live_hub", "label": "Live Coverage", "live": True},
    {"type": "page", "name": "newsroom:videos", "label": "Videos"},
    {"type": "category", "slug": "starlink-ict"},
    {"type": "category", "slug": "solar-power"},
    {"type": "category", "slug": "tech-ict-blog", "label": "Tech Blog"},
    {"type": "category", "slug": "business"},
    {"type": "category", "slug": "sports-culture"},
    {"type": "page", "name": "newsroom:advertise", "label": "Advertise"},
    {"type": "page", "name": "newsroom:about", "label": "About PNGDM"},
]
