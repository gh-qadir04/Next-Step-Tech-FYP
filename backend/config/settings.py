"""
Django settings for the Next Step Tech Services Platform (FYP).

Author: Ghulam Qadir, Roll No S23BDOCS1M01212, BS Computer Science,
The Islamia University of Bahawalpur. Supervisor: Mr. Muhammad Akmal.

Runs out of the box with PostgreSQL (the SRS-preferred database, PostgreSQL
12+). Copy backend/.env.example to backend/.env and set DB_PASSWORD.
Set DATABASE_URL to override everything (e.g. a hosted Postgres).

EMERGENCY FALLBACK ONLY: if DATABASE_URL is unset AND PostgreSQL cannot be
reached, settings fall back to a local SQLite file with a loud warning, so a
demo can still run. SQLite is NOT the normal path for this project.
"""
import os
from datetime import timedelta
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

load_dotenv()  # reads backend/.env if present (see .env.example)

BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: dev-only key. Replace with a real secret in production.
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY", "django-insecure-dev-only-next-step-tech-fyp-2026"
)
DEBUG = os.environ.get("DJANGO_DEBUG", "True") == "True"
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "*"]

INSTALLED_APPS = [
    "daphne",
    "channels",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "corsheaders",
    "users",
    "services",
    "tickets",
    "appointments",
    "payments",
    "knowledgebase",
    "chat",
    "notifications",
    "core",
    "ai_assistant",
    "network",
]

MIDDLEWARE = [
    "django.middleware.gzip.GZipMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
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
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"
# WebSocket chat (v4): in-memory layer = no Redis needed for the single
# local server. Production multi-process: use channels_redis instead.
CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}

# --- Database: PostgreSQL is the primary database ---------------------------
# Configured from backend/.env (DB_NAME/DB_USER/DB_PASSWORD/DB_HOST/DB_PORT)
# or from DATABASE_URL when set. SQLite fallback: see _sqlite_fallback below.
_DB_URL = os.environ.get("DATABASE_URL")
if _DB_URL:
    DATABASES = {"default": dj_database_url.parse(_DB_URL, conn_max_age=600)}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("DB_NAME", "nextstep_tech"),
            "USER": os.environ.get("DB_USER", "nextstep"),
            "PASSWORD": os.environ.get("DB_PASSWORD", "nextstep123"),
            "HOST": os.environ.get("DB_HOST", "localhost"),
            "PORT": os.environ.get("DB_PORT", "5432"),
        }
    }


def _postgres_reachable():
    """True if a TCP connection to the configured Postgres host/port works."""
    import socket

    host = DATABASES["default"].get("HOST") or "localhost"
    port = int(DATABASES["default"].get("PORT") or 5432)
    try:
        with socket.create_connection((host, port), timeout=2):
            return True
    except OSError:
        return False


# Emergency fallback (demo only): if Postgres is unreachable, use SQLite so
# the project still starts, and warn loudly. Do NOT rely on this in production
# or for the FYP submission — install PostgreSQL and create the database.
if not _DB_URL and not _postgres_reachable():
    import warnings

    warnings.warn(
        "PostgreSQL is UNREACHABLE at "
        f"{DATABASES['default']['HOST']}:{DATABASES['default']['PORT']} — "
        "falling back to SQLite (demo only). Install PostgreSQL and create "
        "database 'nextstep_tech' (see START_HERE.md) for the real setup.",
        RuntimeWarning,
        stacklevel=2,
    )
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_USER_MODEL = "users.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Karachi"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
# Ticket attachments (v2.1): uploaded files under backend/media/.
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
DATA_UPLOAD_MAX_MEMORY_SIZE = 22 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 22 * 1024 * 1024
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# CORS: allow the Vite dev server.
CORS_ALLOWED_ORIGINS = [o.strip() for o in os.environ.get("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
CORS_ALLOW_CREDENTIALS = True

# Email: console backend by default for the local FYP demo (reset link is
# printed in the backend terminal and shown on the forgot-password page in
# DEBUG). For real email set EMAIL_BACKEND to the SMTP backend plus
# EMAIL_HOST / EMAIL_PORT / EMAIL_HOST_USER / EMAIL_HOST_PASSWORD in .env.
EMAIL_BACKEND = os.environ.get(
    "EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "support@nextstep.tech")
EMAIL_HOST = os.environ.get("EMAIL_HOST", "localhost")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "true").lower() == "true"
EMAIL_NOTIFICATIONS = os.environ.get("EMAIL_NOTIFICATIONS", "true").lower() == "true"

# Google Sign-In (v19): OAuth Web client ID from Google Cloud Console.
# Same value goes in frontend VITE_GOOGLE_CLIENT_ID. No secret needed
# for ID-token verification.
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")

# Email over HTTPS (v20): Render free blocks SMTP ports 25/465/587, so the
# deployed backend sends via Brevo's HTTPS API when this key is set.
# BREVO_SENDER_EMAIL must be a sender verified in Brevo (a Gmail address
# works, no domain needed). Locally leave blank: console backend is used.
BREVO_API_KEY = os.environ.get("BREVO_API_KEY", "")
BREVO_SENDER_EMAIL = os.environ.get("BREVO_SENDER_EMAIL", "")
BREVO_SENDER_NAME = os.environ.get("BREVO_SENDER_NAME", "Next Step Tech")

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ),
    # config.pagination honours ?page_size= up to 100 (Kanban/search).
    "DEFAULT_PAGINATION_CLASS": "config.pagination.StandardPagination",
}

# --- Ollama Phi-3 (local AI, optional) -------------------------------------
# The project runs fully without Ollama: AI endpoints fall back to the
# knowledge base / keyword classifier. Install Ollama + `ollama pull phi3`
# to enable real local Phi-3 answers. See README_RUN_FYP_V2.1.md.
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "phi3")
OLLAMA_EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")
# Free cloud AI fallback for deployed site (Gemini). Key only in host env.
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
try:
    OLLAMA_TIMEOUT = float(os.environ.get("OLLAMA_TIMEOUT", "120"))
except ValueError:
    OLLAMA_TIMEOUT = 120.0

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=8),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# --- v3 professional settings ---------------------------------------------
# Password reset links point at the React app; email uses the console
# backend in development (the link is printed in the backend terminal).
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://127.0.0.1:5173")
# Manual NayaPay transfer shown to logged-in customers at checkout.
# Override in .env if the receiving account changes.
NAYAPAY_ACCOUNT_NAME = os.environ.get("NAYAPAY_ACCOUNT_NAME", "Ghulam Qadir")
NAYAPAY_ACCOUNT_NUMBER = os.environ.get("NAYAPAY_ACCOUNT_NUMBER", "")
PASSWORD_RESET_TIMEOUT = 60 * 60  # reset token valid for 1 hour

# Rate limiting (DRF throttles, cache-based). Generous limits so a normal
# demo never locks out, while brute force / AI spam is slowed.
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {
    "login": "30/min",
    "password_reset": "10/min",
    "email_code": "5/min",
    "ai": "60/min",
}
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "TIMEOUT": 300, "OPTIONS": {"MAX_ENTRIES": 5000}}}
# v55: sessions from cache first (JWT is primary; admin stays fast),
# persistent DB connections locally too.
SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"
DATABASES["default"].setdefault("CONN_MAX_AGE", 600)
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True

# Security headers. Secure cookies / HSTS only when DJANGO_DEBUG=False
# (local http demo must keep working).
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
