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
        "alex",
        "ab",
        "a1",
        "alex.doe",
        "alex_doe",
        "alex-doe",
        "n1c0l0",
        "a.b-c_d",
        "A" * 30,
    ],
)
def test_accepts(username: str) -> None:
    """Handles that have to work: the shortest one, both separators, a digit."""
    validate(username)


@pytest.mark.parametrize(
    ("username", "code"),
    [
        ("", "blank"),
        ("a", "username_invalid"),
        ("_alex", "username_invalid"),
        ("alex_", "username_invalid"),
        (".alex", "username_invalid"),
        ("alex.", "username_invalid"),
        ("-alex", "username_invalid"),
        ("alex-", "username_invalid"),
        ("al ex", "username_invalid"),
        ("alex!", "username_invalid"),
        ("caf\u00e9", "username_invalid"),  # e with an acute accent
        ("al\u0435x", "username_invalid"),  # Cyrillic e, which renders as Latin
        ("a" * 31, "max_length"),
        ("al..ex", "username_consecutive_dots"),
        ("admin", "username_reserved"),
        ("API", "username_reserved"),
        ("Me", "username_reserved"),
        ("overload", "username_reserved"),
    ],
)
def test_refuses(username: str, code: str) -> None:
    """Each rejection reports the code a client will translate, not the
    sentence, because the code is the part of the contract that is stable
    (§ Localization). Asserting on the message would tie the suite to copy.
    """
    with pytest.raises(ValidationError) as raised:
        validate(username)

    codes = [error.code for error in raised.value.error_dict["username"]]
    assert code in codes, f"expected {code}, got {codes}"


@pytest.mark.django_db
class TestTheDatabaseRefusesWhatValidationWouldHave:
    """Each of these writes goes around the validators on purpose."""

    def test_a_malformed_username(self) -> None:
        """A leading separator gets through no validator, so the constraint is
        what stops a management command or an import script writing it.
        """
        with pytest.raises(IntegrityError, match="accounts_user_username_format"):
            with transaction.atomic():
                User.objects.create(username="_alex")

    def test_two_dots_in_a_row(self) -> None:
        """Held by its own constraint rather than by the format pattern, so that
        the two failures stay distinguishable to whoever is reading a log.
        """
        with pytest.raises(
            IntegrityError, match="accounts_user_username_no_consecutive_dots"
        ):
            with transaction.atomic():
                User.objects.create(username="al..ex")


@pytest.mark.django_db
class TestUniqueness:
    def test_the_same_username_twice_is_refused(self) -> None:
        """The obvious half of uniqueness, and the one an index gives for free."""
        User.objects.create_user("alex")

        with pytest.raises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user("alex")

    def test_the_same_username_in_another_case_is_refused(self) -> None:
        """Or two spellings of one handle become two accounts with two URLs.

        The plain unique index is enough for this because the column can only
        hold lower case (D48): "Alex" has already become "alex" by the time it
        reaches the index.
        """
        User.objects.create_user("alex")

        with pytest.raises(IntegrityError, match="accounts_user_username_key"):
            with transaction.atomic():
                User.objects.create_user("Alex")
