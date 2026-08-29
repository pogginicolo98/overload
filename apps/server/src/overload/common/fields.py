"""Model fields shared by every application."""

from typing import Any

from django.db import models


def to_lower(value: Any) -> Any:
    """Lower a string, and leave anything else — ``None`` included — alone."""
    return value.lower() if isinstance(value, str) else value


class LowercaseFieldMixin(models.Field):  # type: ignore[type-arg]
    """Keep this column in lower case, on the way in and on the way out (D48).

    Two hooks rather than one, because they cover different paths:

    - ``pre_save`` runs for every write, so ``objects.create()`` and
      ``bulk_create()`` are covered as well as ``save()``. It writes the value
      back onto the instance too, or the object in hand would disagree with the
      row it just wrote.
    - ``get_prep_value`` runs for a lookup and for a queryset ``update()``, so
      ``filter(username="Alex")`` finds ``alex`` and no caller has to remember
      to lower an argument.

    Normalising in a manager or a serializer instead would leave both of those
    paths outside it, which is the gap the constraints of D22 exist to close.
    """

    def pre_save(self, model_instance: models.Model, add: bool) -> Any:
        value = to_lower(getattr(model_instance, self.attname))
        setattr(model_instance, self.attname, value)
        return value

    def get_prep_value(self, value: Any) -> Any:
        return to_lower(super().get_prep_value(value))


class LowercaseCharField(LowercaseFieldMixin, models.CharField):  # type: ignore[type-arg]
    """A ``CharField`` that only ever holds lower case."""


class LowercaseEmailField(LowercaseFieldMixin, models.EmailField):  # type: ignore[type-arg]
    """An ``EmailField`` that lowers the local part as well as the domain."""
