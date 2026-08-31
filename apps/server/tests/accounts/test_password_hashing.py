"""Argon2id first, with the older schemes kept behind it (D19)."""

import pytest
from django.contrib.auth.hashers import (
    Argon2PasswordHasher as DjangoArgon2PasswordHasher,
)
from django.contrib.auth.hashers import make_password

from overload.accounts.hashers import Argon2PasswordHasher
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


class TestTheCostParameters:
    """D51: sized for a one-to-two gigabyte machine, not for Django's default.

    The numbers are asserted rather than described, because the whole point of
    D51 is that Django's defaults are not the ones running here — and a comment
    saying so would go stale the day somebody removed the subclass.
    """

    def test_are_the_ones_d51_chose(self) -> None:
        """46 MiB, one pass, one lane."""
        assert Argon2PasswordHasher.memory_cost == 47104
        assert Argon2PasswordHasher.time_cost == 1
        assert Argon2PasswordHasher.parallelism == 1

    def test_are_cheaper_in_memory_than_django_would_have_used(self) -> None:
        """The reason for the subclass, stated as an assertion.

        A failed verification costs the same memory as a successful one, so
        this number is what anyone who can reach the sign-in endpoint can spend
        without knowing a password.
        """
        assert Argon2PasswordHasher.memory_cost < DjangoArgon2PasswordHasher.memory_cost

    def test_leave_the_algorithm_alone(self) -> None:
        """The encoded prefix has to stay the same, or every stored password
        becomes unverifiable rather than merely outdated."""
        assert Argon2PasswordHasher.algorithm == DjangoArgon2PasswordHasher.algorithm


def test_a_hash_made_with_the_old_parameters_is_replaced_on_use() -> None:
    """This is what makes D51 reversible, and it is worth proving rather than
    asserting in prose: measuring these numbers on the real machine and moving
    them costs one sign-in per account, not a migration."""
    user = User.objects.create_user("alex")
    user.password = DjangoArgon2PasswordHasher().encode(PASSWORD, salt="a" * 22)
    user.save()
    expensive = user.password

    user.check_password(PASSWORD)

    user.refresh_from_db()
    assert user.password != expensive
    assert user.password.startswith("argon2$argon2id$")
    assert "m=47104" in user.password
