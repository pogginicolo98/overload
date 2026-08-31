from typing import Any

from django.apps import AppConfig
from django.utils import timezone


def record_last_login(sender: Any, user: Any, **kwargs: Any) -> None:
    """Write `last_login` without counting it as a change to the profile.

    Django's own receiver does `user.save(update_fields=["last_login"])`, which
    goes through `BaseModel.save` and increments `version` — so signing in would
    move the `ETag` of a resource whose representation had not changed.

    That is not cosmetic. A phone leaving the gym with a queued profile write
    would come back to a `412` because somebody signed in on a laptop, and D24
    says a `412` is a question for the person: this one has no answer, because
    nothing they can see is different.

    So the rule this establishes, and § Conventions records: **`version` counts
    changes to the resource.** A field written by machinery rather than by a
    person is written with `update()`, which does not go through `save()`.
    """
    now = timezone.now()
    type(user).objects.filter(pk=user.pk).update(last_login=now)
    # Kept in step in memory too, the way Django's receiver leaves it.
    user.last_login = now


class AccountsConfig(AppConfig):
    name = "overload.accounts"

    def ready(self) -> None:
        """Replace Django's last-login receiver with one that does not bump the
        version. Disconnected by the dispatch_uid django.contrib.auth uses."""
        from django.contrib.auth.models import update_last_login
        from django.contrib.auth.signals import user_logged_in

        user_logged_in.disconnect(update_last_login, dispatch_uid="update_last_login")
        user_logged_in.connect(
            record_last_login, dispatch_uid="overload.accounts.record_last_login"
        )
