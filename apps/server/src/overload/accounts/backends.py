"""Signing in with a username or a verified email address (D20)."""

from typing import Any

from django.contrib.auth.backends import ModelBackend
from django.http import HttpRequest

from .models import User


class UsernameOrEmailBackend(ModelBackend):
    """Look an account up by whichever of the two was typed.

    **The two spaces cannot overlap**, so one query is enough and there is
    never a choice to make: a username cannot contain ``@`` — the format
    constraint of D19 forbids it, in the database as well as in the validator —
    and an address must. Case is already handled, because D48 stores both
    columns in lower case and the fields lower a lookup.
    """

    def authenticate(
        self,
        request: HttpRequest | None,
        username: str | None = None,
        password: str | None = None,
        **kwargs: Any,
    ) -> User | None:
        if not username or not password:
            return None

        lookup = {"email": username} if "@" in username else {"username": username}
        try:
            user = User.objects.get(**lookup)
        except User.DoesNotExist:
            # Hash anyway. Otherwise an unknown account answers in a
            # millisecond and a wrong password in twenty-three, and the
            # difference tells anyone who measures it which usernames exist —
            # which is the disclosure D20 refuses.
            User().set_password(password)
            return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
