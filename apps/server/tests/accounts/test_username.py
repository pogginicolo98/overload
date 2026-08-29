"""The username rules of D19, at both levels that enforce them.

The validators are what produce a usable error; the database constraints are
what protect the data from every path that never reaches a validator — a
management command, an import script, a fix applied by hand in a shell. The two
halves are tested separately, and the second half deliberately bypasses the
first.
"""

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from overload.accounts.models import User


def validate(username: str) -> None:
    """Run the field validators alone, without touching the database."""
    User(username=username, password="unused").full_clean(
        validate_unique=False, validate_constraints=False
    )


@pytest.mark.parametrize(
    "username",
    [
        "nicolo",
        "ab",
        "a1",
        "nicolo.poggi",
        "nicolo_poggi",
        "nicolo-poggi",
        "n1c0l0",
        "a.b-c_d",
        "A" * 30,
    ],
)
def test_accepts(username: str) -> None:
    validate(username)


@pytest.mark.parametrize(
    ("username", "code"),
    [
        ("", "blank"),
        ("a", "username_invalid"),
        ("_nicolo", "username_invalid"),
        ("nicolo_", "username_invalid"),
        (".nicolo", "username_invalid"),
        ("nicolo.", "username_invalid"),
        ("-nicolo", "username_invalid"),
        ("nicolo-", "username_invalid"),
        ("nico lo", "username_invalid"),
        ("nicolo!", "username_invalid"),
        ("nicol\u00f2", "username_invalid"),  # o with a grave accent
        ("nic\u043elo", "username_invalid"),  # Cyrillic o, which renders as Latin
        ("a" * 31, "max_length"),
        ("nico..lo", "username_consecutive_dots"),
        ("admin", "username_reserved"),
        ("API", "username_reserved"),
        ("Me", "username_reserved"),
        ("overload", "username_reserved"),
    ],
)
def test_refuses(username: str, code: str) -> None:
    with pytest.raises(ValidationError) as raised:
        validate(username)

    codes = [error.code for error in raised.value.error_dict["username"]]
    assert code in codes, f"expected {code}, got {codes}"


@pytest.mark.django_db
class TestTheDatabaseRefusesWhatValidationWouldHave:
    """Each of these writes goes around the validators on purpose."""

    def test_a_malformed_username(self) -> None:
        with pytest.raises(IntegrityError, match="accounts_user_username_format"):
            with transaction.atomic():
                User.objects.create(username="_nicolo")

    def test_two_dots_in_a_row(self) -> None:
        with pytest.raises(
            IntegrityError, match="accounts_user_username_no_consecutive_dots"
        ):
            with transaction.atomic():
                User.objects.create(username="nico..lo")


@pytest.mark.django_db
class TestUniqueness:
    def test_the_same_username_twice_is_refused(self) -> None:
        User.objects.create_user("nicolo")

        with pytest.raises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user("nicolo")

    def test_the_same_username_in_another_case_is_refused(self) -> None:
        """Or Nicolo and nicolo become two accounts with two public URLs."""
        User.objects.create_user("nicolo")

        with pytest.raises(IntegrityError, match="accounts_user_username_unique_ci"):
            with transaction.atomic():
                User.objects.create_user("Nicolo")
