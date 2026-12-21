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
    "rest_framework",
    "drf_spectacular",
    "overload.common",
    "overload.accounts",
    "overload.exercises",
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

# Signing in accepts a username or a verified email (D20). The admin gets the
# same behaviour, which is a small bonus rather than a decision.
AUTHENTICATION_BACKENDS = [
    "overload.accounts.backends.UsernameOrEmailBackend",
]

# D18: about a year, refreshed on use, because this is an application opened
# when somebody goes to the gym rather than a website. It is applied to the
# session at sign-in rather than through SESSION_COOKIE_AGE, which is one
# setting for the whole site: a year-long cookie on a phone that logs sets is a
# different risk from one on a laptop that can change anybody's password, and
# the admin keeps Django's two weeks.
OVERLOAD_SESSION_SECONDS = 60 * 60 * 24 * 365

# Where the browser reaches this application, which the server needs only to put
# a link in an email. Everything else is same-origin and needs no such thing.
OVERLOAD_PUBLIC_URL = env("OVERLOAD_PUBLIC_URL", default="http://localhost:5173")

# Mail, read as a URL so that the whole of it is one environment variable
# (django-environ knows the schemes). No provider configured means the dummy
# backend, and D20 asks the application to degrade rather than raise: whether the
# email section is available is derived from this and is not a second flag to
# keep in step with it.
EMAIL_CONFIG = env.email_url("DJANGO_EMAIL_URL", default="dummymail://")
vars().update(EMAIL_CONFIG)
OVERLOAD_EMAIL_ENABLED = (
    EMAIL_CONFIG["EMAIL_BACKEND"] != "django.core.mail.backends.dummy.EmailBackend"
)
DEFAULT_FROM_EMAIL = env("DJANGO_FROM_EMAIL", default="overload@localhost")

# A verification link is followed from a mailbox, which somebody opens when they
# next look at their phone. Long enough for that, short enough that a message
# sitting in an old inbox is not a way in.
OVERLOAD_EMAIL_TOKEN_MAX_AGE = 60 * 60 * 24 * 3

# How long an invitation stays good. D10 asks for an expiry without naming one;
# long enough that somebody can accept it when they next look at their phone,
# short enough that a link forgotten in a chat does not stay a way in for ever.
OVERLOAD_INVITATION_DAYS = 7
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

# D52. Not the default LocMemCache, which is a dictionary inside one process:
# Gunicorn runs several, so a rate limit counted there would be multiplied by
# the worker count and would change silently the day that count did. The table
# is created by a migration in `common`, so it arrives with the migrate step
# D35 already runs rather than as a second command to remember.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "cache_entry",
    }
}

REST_FRAMEWORK = {
    # A cookie, per D18. The token of the native client is added beside this one
    # when that client exists, and authorization never inspects which arrived.
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    # The safe default: an endpoint is closed unless it says otherwise, so
    # forgetting to think about permissions fails shut (§ Security).
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    # JSON and nothing else. The browsable API is a debugging tool and is added
    # in local.py, where it cannot be reached from outside.
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "EXCEPTION_HANDLER": "overload.common.errors.exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_RATES": {
        # Two windows per identity, because a per-minute limit alone still
        # allows thousands of guesses a day against one account — and with
        # Argon2 (D51) each of those costs the server 46 MiB.
        "sign_in_username_minute": "5/min",
        "sign_in_username_hour": "30/hour",
        "sign_in_address": "20/min",
        # Registering is a once-in-a-lifetime act per person, and opening a link
        # a handful of times. Both are only limited per address: a token has no
        # small space to guess at, so there is nothing to protect per token.
        "register_address": "10/hour",
        "invitation_check_address": "30/hour",
        # Setting an address checks a password, so it is limited like signing in
        # rather than like an ordinary write.
        "pending_email_address": "10/hour",
        "verify_email_address": "30/hour",
    },
    # No proxy in front by default, so the address is the one on the socket.
    # production.py raises this; D52 says why it matters.
    "NUM_PROXIES": 0,
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Overload API",
    "VERSION": "v1",
    "DESCRIPTION": "The backend every Overload client talks to.",
    # The schema is a file committed to specs/ and compared by CI (D26). It is
    # not served: an endpoint nobody consumes is surface nobody watches.
    "SERVE_INCLUDE_SCHEMA": False,
    "SCHEMA_PATH_PREFIX": "/api/v[0-9]",
    "COMPONENT_SPLIT_REQUEST": True,
    # The default hook, and one of ours that marks every response field as
    # required, since DRF never leaves one out (overload/common/schema.py).
    "POSTPROCESSING_HOOKS": [
        "drf_spectacular.hooks.postprocess_schema_enums",
        "overload.common.schema.require_every_response_field",
    ],
}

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
