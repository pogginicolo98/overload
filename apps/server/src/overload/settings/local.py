"""Settings for a developer's machine.

D37: the database runs in Docker through compose.yaml, the application runs on
the host, so that a breakpoint and a reload behave the way they should.
"""

from .base import *  # noqa: F403

DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]

# Mail is printed rather than sent, so the whole verification flow can be
# followed here without a provider (D20). It counts as configured, because
# it works.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
OVERLOAD_EMAIL_ENABLED = True

# The browsable API is a debugging convenience, and it is only ever reachable
# from this machine.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,  # noqa: F405
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
}
