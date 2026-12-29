# -*- coding: utf-8 -*-
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = 'django-insecure-miroha-crypto-secret-key-payload-2026'
DEBUG = True
ALLOWED_HOSTS = ['*']

# 🪐 ВХОДНЫЕ ВАГОНЫ И ТЯЖЕЛЫЙ СОСТАВ ХОЛДИНГА
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # ИТР-Приложения песочницы
    'rest_framework',
    'sslserver',
    'storage_control',
]

MIDDLEWARE = [
    "storage_control.kzh_cabinet_middleware.KzhClientCabinetMiddleware",
    "storage_control.aosr_passport_middleware.AosrPassportHeaderMiddleware",
    "storage_control.middleware.YozhikPulseMiddleware",
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    "storage_control.staff_auth_gate.InternalStaffAuthMiddleware",
    "storage_control.client_access_adaptive.ClientTokenAndAdaptiveStyleMiddleware",
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'storage_control', 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'

# 🪐 БЕССМЕРТНАЯ АВТОНОМНАЯ БАЗА ПЕСОЧНИЦЫ ДЛЯ LOCALHOST (БЕЗ DOCKER-ЗАВИСИМОСТЕЙ)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
        'OPTIONS': {
            'timeout': 30,
        },
    }
}


AUTH_PASSWORD_VALIDATORS = []
LANGUAGE_CODE = 'ru-ru'
TIME_ZONE = 'Europe/Moscow'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'static_root')
MEDIA_URL = 'media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

X_FRAME_OPTIONS = 'SAMEORIGIN'
CSRF_FAILURE_VIEW = "storage_control.staff_auth_gate.staff_csrf_failure_view"

from django.db.backends.signals import connection_created

def _configure_sqlite_wal(sender, connection, **kwargs):
    if connection.vendor == "sqlite":
        with connection.cursor() as cur:
            cur.execute("PRAGMA journal_mode=WAL;")
            cur.execute("PRAGMA synchronous=NORMAL;")
            cur.execute("PRAGMA busy_timeout=30000;")

connection_created.connect(_configure_sqlite_wal, dispatch_uid="familymiro_sqlite_wal")

import os as _pgml_os
if "DATABASES" in globals() and isinstance(DATABASES, dict):
    DATABASES["pgml"] = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": _pgml_os.environ.get("PGML_DB", "postgresml"),
        "USER": _pgml_os.environ.get("PGML_USER", "postgresml"),
        "PASSWORD": _pgml_os.environ.get("PGML_PASSWORD", "change_me_pgml"),
        "HOST": _pgml_os.environ.get("PGML_HOST", "127.0.0.1"),
        "PORT": _pgml_os.environ.get("PGML_PORT", "5433"),
    }
