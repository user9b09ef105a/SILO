from pathlib import Path
import os
import hashlib
import secrets

BASE_DIR = Path(__file__).resolve().parent.parent
_agent_secret = os.environ.get("SILO_DESK_AGENT_TOKEN", "")
SECRET_KEY = os.environ.get("SILO_DESK_SECRET_KEY") or (hashlib.sha256(("silo-desk-signing:" + _agent_secret).encode()).hexdigest() if _agent_secret else secrets.token_urlsafe(48))
DEBUG = False
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "no-referrer"
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "[::1]"]

INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "channels",
    "deskapp",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "deskapp.middleware.LocalOnlyMutationMiddleware",
]

ROOT_URLCONF = "silodesk.urls"
ASGI_APPLICATION = "silodesk.asgi.application"

TEMPLATES = [{
    "BACKEND": "django.template.backends.jinja2.Jinja2",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"environment": "silodesk.jinja2.environment"},
}]

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

LANGUAGE_CODE = "en"
LANGUAGES = [("en", "English"), ("fa", "فارسی")]
USE_I18N = False
USE_TZ = True
TIME_ZONE = "UTC"

SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"
SESSION_COOKIE_NAME = "silo_desk_session"
SESSION_COOKIE_SAMESITE = "Strict"
CSRF_COOKIE_NAME = "silo_desk_csrf"
CSRF_COOKIE_SAMESITE = "Strict"
CSRF_TRUSTED_ORIGINS = ["http://127.0.0.1:8787", "http://localhost:8787"]
DATA_UPLOAD_MAX_MEMORY_SIZE = 60 * 1024 * 1024

REDIS_URL = os.environ.get("SILO_DESK_REDIS_URL", "redis://redis:6379/0")
SILO_DESK_AGENT_TOKEN = os.environ.get("SILO_DESK_AGENT_TOKEN", "")
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {"hosts": [REDIS_URL]},
    }
}
CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = os.environ.get("SILO_DESK_CELERY_RESULT_BACKEND", "redis://redis:6379/1")
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 900
CELERY_TASK_SOFT_TIME_LIMIT = 840
CELERY_RESULT_EXPIRES = 86400
CELERY_BEAT_SCHEDULE = {
    "silo-desk-worker-heartbeat": {
        "task": "deskapp.tasks.worker_heartbeat",
        "schedule": 5.0,
    },
    "silo-desk-clean-stale-previews": {
        "task": "deskapp.tasks.cleanup_stale_previews",
        "schedule": 3600.0,
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
