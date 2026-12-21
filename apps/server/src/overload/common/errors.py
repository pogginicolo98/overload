"""The one shape every error response takes.

§ The API contract: a machine-readable ``code`` the client translates, a
``detail`` in English for a log and for whoever is debugging, and — for a
validation failure — a ``fields`` map of per-field codes. A code is part of the
contract exactly like a field name: renaming one leaves an older client showing
nothing, so it is chosen once and kept.

Nothing here sends a sentence meant for a person. The client owns the words
(§ Localization), and the server owns the identifiers.
"""

from typing import Any

from django.core.exceptions import PermissionDenied
from django.http import Http404
from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.views import exception_handler as drf_exception_handler

VALIDATION_FAILED = "validation_failed"


def _codes_by_field(exc: exceptions.ValidationError) -> dict[str, list[str]]:
    """Flatten DRF's per-field errors into ``{field: [code, ...]}``.

    DRF nests the codes the same way it nests the messages, and a client only
    needs to know which field was refused and why, so anything deeper is
    flattened rather than passed on in a shape nobody agreed to.
    """
    codes = exc.get_codes()
    if not isinstance(codes, dict):
        # A validation error raised on the serializer as a whole rather than on
        # a field. DRF files it under a key of its own.
        return {api_settings.NON_FIELD_ERRORS_KEY: _as_list(codes)}
    # A key is a field name, or the position of an item when the error comes
    # from a list: `ListField` reports the item that failed by its index. JSON
    # would turn that integer into a string on the way out anyway; doing it here
    # keeps the declared return type true.
    return {str(field): _as_list(value) for field, value in codes.items()}


def _as_list(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return sorted({code for nested in value.values() for code in _as_list(nested)})
    return [code for item in value for code in _as_list(item)]


def exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """Rewrite DRF's error body into the envelope, and 401 what deserves it."""
    # DRF translates these two inside its own handler but leaves `exc` alone,
    # and the code and the status below both come from the translated one.
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, PermissionDenied):
        exc = exceptions.PermissionDenied()

    response = drf_exception_handler(exc, context)
    if response is None:
        # Not something DRF is willing to describe: an unhandled exception,
        # which must stay a 500 and must not leak its message to a client.
        return None

    if isinstance(exc, exceptions.ValidationError):
        response.data = {
            "code": VALIDATION_FAILED,
            "detail": "One or more fields were not accepted.",
            "fields": _codes_by_field(exc),
        }
    elif isinstance(exc, exceptions.APIException):
        code = exc.get_codes()
        response.data = {
            "code": code if isinstance(code, str) else exc.default_code,
            "detail": str(exc.detail),
        }

    if isinstance(exc, exceptions.NotAuthenticated | exceptions.AuthenticationFailed):
        # DRF answers 403 to both of these, because no authenticator offers a
        # WWW-Authenticate header and the specification reserves 401 for
        # responses that carry one. A client needs the distinction more than the
        # header: 401 means "sign in", 403 means "you are signed in and this is
        # not yours", and conflating them makes the first indistinguishable from
        # the second — which is the difference between showing a login form and
        # showing an error nobody can act on.
        response.status_code = 401

    return response
