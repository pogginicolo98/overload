"""The preference constraints of D22, each shown refusing what it names.

Every one of these writes bypasses validation, because that is the point: a
constraint protects the data against every path, and a constraint with no test
is a claim.
"""

from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction

from overload.accounts.models import MAX_REST_SECONDS, User

pytestmark = pytest.mark.django_db


def create(**fields: object) -> User:
    """Write a user through the plain manager, which runs no validators.

    That is deliberate for every test here: what has to refuse the value
    is the constraint, not the field.
    """
    with transaction.atomic():
        return User.objects.create(username="alex", **fields)


def test_a_rest_longer_than_the_bound_is_refused() -> None:
    """An hour between two sets is a typo, and the database says so."""
    with pytest.raises(
        IntegrityError, match="accounts_user_default_rest_seconds_bounded"
    ):
        create(default_rest_seconds=MAX_REST_SECONDS + 1)


def test_a_rest_at_the_bound_is_accepted() -> None:
    """The bound is inclusive.

    A constraint one step too tight does not protect data, it rejects
    legitimate data — and does it in a gym, mid-session.
    """
    user = create(default_rest_seconds=MAX_REST_SECONDS)

    assert user.default_rest_seconds == MAX_REST_SECONDS


def test_a_negative_rest_is_refused() -> None:
    """The lower bound is there without being declared.

    PositiveIntegerField is written as a CHECK of its own on PostgreSQL,
    so adding a second one would be duplication rather than safety.
    """
    with pytest.raises(IntegrityError, match="accounts_user_default_rest_seconds"):
        create(default_rest_seconds=-1)


@pytest.mark.parametrize("weight", [Decimal("0"), Decimal("-1.5")])
def test_a_body_weight_that_is_not_positive_is_refused(weight: Decimal) -> None:
    """Zero and below are not weights.

    A bad one distorts the volume of every bodyweight exercise it is later
    frozen onto, which is a wrong number stored silently — the worst
    failure this product has.
    """
    with pytest.raises(IntegrityError, match="accounts_user_body_weight_positive"):
        create(body_weight=weight)


def test_no_body_weight_is_accepted() -> None:
    """It is asked for at the moment a set needs it, not before."""
    """It is asked for at the moment a set needs it, not before."""
    user = create(body_weight=None)

    assert user.body_weight is None


def test_an_unknown_locale_is_refused() -> None:
    """A set of choices is constrained in the database too (D22).

    Field choices are only checked by validation, so a value that never
    passed through a form would otherwise walk straight in.
    """
    with pytest.raises(IntegrityError, match="accounts_user_locale_known"):
        create(locale="fr")


def test_an_unknown_unit_is_refused() -> None:
    """As above: a set of choices is an invariant, not a form widget."""
    with pytest.raises(IntegrityError, match="accounts_user_units_known"):
        create(units="stones")
