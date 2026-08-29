"""Settings shared by every environment.

Anything that differs between a laptop and the server is read from the
environment here (D45), and nothing that would be wrong in production is given a
default. A missing variable therefore stops the application at start-up with a
message naming it, which is the failure everyone wants: the alternative is a
development secret quietly reaching a server.
"""

from pathlib import Path

import environ

# This file is src/overload/settings/base.py, so apps/server is four levels up.
BASE_DIR = Path(__file__).resolve().parents[3]

env = environ.Env()
# Only ever present on a developer's machine: D35 passes the environment to the
# container directly. read_env does nothing when the file is absent.
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = False
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=[])

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "overload.urls"
WSGI_APPLICATION = "overload.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
            ],
        },
    },
]

# D16: PostgreSQL everywhere, including the test suite, so that constraint
# behaviour, transaction semantics and timezone handling are exercised for real.
DATABASES = {"default": env.db("DATABASE_URL")}

# Our own models take their primary key from common.models.BaseModel, which is a
# UUIDv7. This only settles what Django hands to a third-party app that declares
# no key of its own.
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LANGUAGE_CODE = "en-us"
# Every timestamp the API sends is UTC and the client formats it; a session's
# date is a date and has no timezone at all.
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
