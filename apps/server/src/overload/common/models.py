"""The base every stored row is built on."""

from typing import Any
from uuid import uuid7

from django.db import models
from django.db.models.expressions import CombinedExpression


class BaseModel(models.Model):
    """The key, the timestamps and the version every row of ours carries.

    **The key is a UUIDv7** rather than a sequential integer, because
    identifiers reach shared URLs and API payloads and a counter would tell
    everyone how many people use the instance (D19). Version 7 rather than 4 so
    that the keys stay ordered by creation time and the index stays compact,
    which is what makes the choice nearly free.

    **``version`` is what the ``ETag`` of D24 is derived from.** A write carries
    the version of the row it believes it is updating, and the server refuses it
    with ``412`` if the row moved on in the meantime — a phone leaving the gym
    with a queued write must not silently overwrite an edit made from a browser.
    The increment happens here rather than in each view, so that no write path
    can forget it.
    """

    id = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    version = models.PositiveIntegerField(default=1, editable=False)

    class Meta:
        abstract = True

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Save the row, counting the write in ``version``.

        The increment is an ``F`` expression so that the database does the
        arithmetic: two updates racing each other produce 2 and 3, where
        reading the value into Python first would let both write 2 and lose a
        version — which is the exact conflict ``version`` exists to detect.

        ``update_fields`` has to be widened, or a caller naming the one field
        it touched would silently write neither the new version nor the new
        ``updated_at``, since ``auto_now`` only fires for fields being saved.
        Positional arguments to ``save()`` are deprecated in Django 5.1, so only
        the keyword is read.
        """
        is_update = not self._state.adding
        if is_update:
            self.version = models.F("version") + 1
            update_fields = kwargs.get("update_fields")
            if update_fields is not None:
                kwargs["update_fields"] = {*update_fields, "version", "updated_at"}

        super().save(*args, **kwargs)

        # An F expression is still sitting on the instance; the row now holds a
        # number, and the caller expects to read one back.
        if isinstance(self.version, CombinedExpression):
            self.refresh_from_db(using=kwargs.get("using"), fields=["version"])
