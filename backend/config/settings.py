"""Настройки локального однопользовательского приложения."""
import os
import secrets
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY") or secrets.token_urlsafe(48)
DEBUG = False
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

INSTALLED_APPS = ["harvest"]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
]
CSRF_FAILURE_VIEW = "harvest.views.csrf_failure"
CSRF_TRUSTED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
CSRF_COOKIE_HTTPONLY = True
DATA_UPLOAD_MAX_MEMORY_SIZE = 64 * 1024
LANGUAGE_CODE = "ru"
TIME_ZONE = "UTC"
USE_TZ = True

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("HARVEST_DB_PATH", BASE_DIR / "db.sqlite3"),
        # Вторая запись ждёт завершения первой даже до чтения остатка.
        "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 10},
        # Для теста конкурентной записи нужен файл, общий для двух соединений.
        "TEST": {"NAME": Path(tempfile.gettempdir()) / f"harvest-test-{os.getpid()}.sqlite3"},
    }
}
