"""The lowercase fields of D48, exercised through the model that uses them.

They are tested here rather than in tests/accounts because what is being proved
belongs to the field: that every path in and out of the database is normalised,
not that a user has a handle.
"""

import pytest
from django.db import IntegrityError, connection, transaction

from overload.accounts.models import User

pytestmark = pytest.mark.django_db

# One statement per column rather than one interpolated template: a column name
# cannot be a query parameter, and assembling SQL from a string is the habit
# § Security asks not to have, even where every part of it is a literal.
NOT_LOWER_CASE = {
    "accounts_user_username_lowercase": (
        "UPDATE accounts_user SET username = 'NOTLOWER' WHERE id = %s"
    ),
    "accounts_user_email_lowercase": (
        "UPDATE accounts_user SET email = 'NOT@LOWER.CASE' WHERE id = %s"
    ),
    "accounts_user_pending_email_lowercase": (
        "UPDATE accounts_user SET pending_email = 'NOT@LOWER.CASE' WHERE id = %s"
    ),
}


def test_a_value_typed_with_capitals_is_stored_lower_case() -> None:
    """The column holds one spelling of a handle, not two (D48).

    Read straight out of the database rather than off the instance, so
    that a value normalised only in Python could not pass this.
    """
    User.objects.create_user("Alex")

    assert User.objects.values_list("username", flat=True).get() == "alex"


def test_the_instance_in_hand_agrees_with_the_row_just_written() -> None:
    """pre_save writes the value back onto the object.

    Normalising only on the way to the database would leave the caller holding
    "Alex" while the row said "alex" — the same disagreement the version field
    has to refresh away, and a much easier one to build a bug on.
    """
    user = User.objects.create_user("Alex")

    assert user.username == "alex"


def test_a_lookup_normalises_its_argument() -> None:
    """This is what makes signing in work without anyone remembering to.

    Django's ModelBackend fetches an account with an exact match; the field
    lowering the lookup is what keeps that from failing for somebody typing
    their own handle with a capital.
    """
    User.objects.create_user("alex")

    assert User.objects.filter(username="ALEX").exists()
    assert User.objects.get(username="Alex").username == "alex"


def test_an_address_is_lowered_in_full_not_only_its_domain() -> None:
    """BaseUserManager.normalize_email lowers only the domain, which would
    leave Alex@example.com and alex@example.com as two rows."""
    user = User.objects.create_user("alex", email="Alex@EXAMPLE.COM")

    assert user.email == "alex@example.com"


def test_a_queryset_update_is_normalised_too() -> None:
    """update() never calls save(), so a field that only hooked pre_save would
    let this one through."""
    user = User.objects.create_user("alex")

    User.objects.filter(pk=user.pk).update(display_name="Alex", pending_email="A@B.COM")

    user.refresh_from_db()
    assert user.pending_email == "a@b.com"
    # display_name is an ordinary field: what somebody capitalises is theirs.
    assert user.display_name == "Alex"


def test_no_value_at_all_survives_normalisation() -> None:
    """None has no .lower(), and both address fields are optional."""
    user = User.objects.create_user("alex")

    assert user.email is None
    assert user.pending_email is None


class TestTheDatabaseKeepsTheInvariantItself:
    """The field can be gone around; the constraint cannot.

    Raw SQL is the honest way to test this, because every route through the ORM
    is normalised by the field and would never reach the constraint.
    """

    @pytest.mark.parametrize("constraint", NOT_LOWER_CASE)
    def test_refuses_a_value_that_is_not_lower_case(
        self, constraint: str, user: User
    ) -> None:
        """Each column names the constraint that turned it down.

        Matching the constraint name rather than just the exception is
        what keeps this from passing on some unrelated violation.
        """
        with pytest.raises(IntegrityError, match=constraint):
            with transaction.atomic(), connection.cursor() as cursor:
                cursor.execute(NOT_LOWER_CASE[constraint], [str(user.id)])
