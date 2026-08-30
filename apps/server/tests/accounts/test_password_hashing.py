"""Argon2id first, with the older schemes kept behind it (D19)."""

import pytest
from django.contrib.auth.hashers import make_password

from overload.accounts.models import User

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"


def test_a_password_is_hashed_with_argon2id(user: User) -> None:
    """The variant matters: Argon2id is the one that resists both a
    side-channel attack and a GPU, which is why D19 names it rather than
    just saying Argon2."""
    assert user.password.startswith("argon2$argon2id$")


def test_a_password_hashed_by_an_older_scheme_still_verifies() -> None:
    """PBKDF2 stays in the list behind Argon2id, so an existing hash keeps
    working instead of locking its owner out on the day the list changed.
    """
    user = User.objects.create_user("alex")
    user.password = make_password(PASSWORD, hasher="pbkdf2_sha256")
    user.save()

    assert user.check_password(PASSWORD)


def test_an_older_hash_is_replaced_the_next_time_it_is_used() -> None:
    """This is what "kept behind it" buys: nobody has to migrate anything, and
    a password stops being stored under the weaker scheme the first time its
    owner signs in."""
    user = User.objects.create_user("alex")
    user.password = make_password(PASSWORD, hasher="pbkdf2_sha256")
    user.save()
    assert user.password.startswith("pbkdf2_sha256$")

    user.check_password(PASSWORD)

    user.refresh_from_db()
    assert user.password.startswith("argon2$argon2id$")
