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
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.messages",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "overload.common",
    "overload.accounts",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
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
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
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

# D19. Changing this once migrations exist is the most painful change Django
# has, which is why every part of the model was settled before the first one.
AUTH_USER_MODEL = "accounts.User"

# Argon2id resists GPU cracking by construction rather than by iteration count.
# Django defaults to PBKDF2 only to avoid a dependency; the rest of the list is
# kept behind it so a password hashed by an older scheme is rehashed the next
# time its owner signs in.
PASSWORD_HASHERS = [
    # Ours, not Django's: same algorithm, cost parameters sized for the machine
    # in D17 rather than for a server with memory to spare (D51).
    "overload.accounts.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.ScryptPasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation."
        "UserAttributeSimilarityValidator"
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
# Every timestamp the API sends is UTC and the client formats it; a session's
# date is a date and has no timezone at all.
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
