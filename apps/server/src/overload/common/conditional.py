"""Conditional reads and writes, which D24 makes part of the contract.

DRF has none of this, so it is a mixin of ours — applied to a view rather than
offered as a checklist a view remembers to run, because a check that has to be
remembered is a check that will one day be forgotten on the one endpoint where it
mattered.

Two halves, and the second is worth more than the first:

**Writes.** A phone can leave the gym with a queued write while the same row is
edited from a browser (D21). Every write therefore carries the version of the row
it believes it is updating, and the server refuses it rather than overwriting the
newer value. A write with no version at all is refused too — that is what makes
the check the contract rather than something each client opts into.

**Reads.** The same tag answers `If-None-Match` with `304` and no body. The
session prefetch will be the largest request this product makes, and reopening
the application on a gym connection should cost a header exchange rather than
tens of kilobytes.
"""

from typing import Any

from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.request import Request
from rest_framework.response import Response

from .models import BaseModel

PRECONDITION_REQUIRED = "precondition_required"
PRECONDITION_FAILED = "precondition_failed"


class PreconditionRequired(APIException):
    """`428`: the write did not say which version it was replacing."""

    status_code = status.HTTP_428_PRECONDITION_REQUIRED
    default_detail = "This write must carry an If-Match header with an ETag."
    default_code = PRECONDITION_REQUIRED


class PreconditionFailed(APIException):
    """`412`: it said, and the answer is no.

    A question for the person and not an error to swallow: the interface has to
    say the row changed elsewhere and let them choose. An automatic retry that
    dropped the `If-Match` would defeat the whole point (D24).
    """

    status_code = status.HTTP_412_PRECONDITION_FAILED
    default_detail = "The resource changed since it was last read."
    default_code = PRECONDITION_FAILED


def etag_for(instance: BaseModel) -> str:
    """The row's version, as an entity tag.

    A strong tag, because `If-Match` is defined only for strong comparison. What
    that overstates is small and worth naming: two representations of one version
    are identical unless the serializer itself changed, which is a contract change
    that comes with a new schema and a client rebuilt against it (D26, D30).
    """
    return f'"{instance.version}"'


def _presented_tags(request: Request, header: str) -> set[str] | None:
    """The tags a header offers, or None when it offers none."""
    raw = request.headers.get(header)
    if raw is None:
        return None
    return {tag.strip() for tag in raw.split(",") if tag.strip()}


class ConditionalMixin:
    """Mixed into a DRF generic view whose ``get_object`` returns a `BaseModel`."""

    def retrieve(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """Answer with the resource and its tag, or `304` if it has not moved."""
        instance = self.get_object()  # type: ignore[attr-defined]
        tag = etag_for(instance)

        presented = _presented_tags(request, "If-None-Match")
        if presented is not None and (tag in presented or "*" in presented):
            # No body, and no serializer run either: the point of this is to
            # spend a header exchange instead of a payload.
            return Response(status=status.HTTP_304_NOT_MODIFIED, headers={"ETag": tag})

        response: Response = super().retrieve(request, *args, **kwargs)  # type: ignore[misc]
        response.headers["ETag"] = tag
        return response

    def update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """Write it, but only if the client knew which version it was replacing."""
        instance = self.get_object()  # type: ignore[attr-defined]
        presented = _presented_tags(request, "If-Match")

        if presented is None:
            raise PreconditionRequired
        if "*" in presented:
            # `If-Match: *` is valid HTTP and means "any current version", which
            # is precisely the opt-out D24 refuses to offer: two characters and
            # the check is gone. A version or nothing.
            raise PreconditionRequired
        if etag_for(instance) not in presented:
            raise PreconditionFailed

        response: Response = super().update(request, *args, **kwargs)  # type: ignore[misc]
        # Re-read for the version the write produced. One extra select on a write
        # path, in exchange for the client holding a tag it can use immediately
        # rather than having to fetch the row again to find out.
        response.headers["ETag"] = etag_for(self.get_object())  # type: ignore[attr-defined]
        return response
