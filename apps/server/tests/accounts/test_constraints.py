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
    with transaction.atomic():
        return User.objects.create(username="nicolo", **fields)


def test_a_rest_longer_than_the_bound_is_refused() -> None:
    with pytest.raises(
        IntegrityError, match="accounts_user_default_rest_seconds_bounded"
    ):
        create(default_rest_seconds=MAX_REST_SECONDS + 1)


def test_a_rest_at_the_bound_is_accepted() -> None:
    user = create(default_rest_seconds=MAX_REST_SECONDS)

    assert user.default_rest_seconds == MAX_REST_SECONDS


def test_a_negative_rest_is_refused() -> None:
    with pytest.raises(IntegrityError, match="accounts_user_default_rest_seconds"):
        create(default_rest_seconds=-1)


@pytest.mark.parametrize("weight", [Decimal("0"), Decimal("-1.5")])
def test_a_body_weight_that_is_not_positive_is_refused(weight: Decimal) -> None:
    with pytest.raises(IntegrityError, match="accounts_user_body_weight_positive"):
        create(body_weight=weight)


def test_no_body_weight_is_accepted() -> None:
    """It is asked for at the moment a set needs it, not before."""
    user = create(body_weight=None)

    assert user.body_weight is None


def test_an_unknown_locale_is_refused() -> None:
    with pytest.raises(IntegrityError, match="accounts_user_locale_known"):
        create(locale="fr")


def test_an_unknown_unit_is_refused() -> None:
    with pytest.raises(IntegrityError, match="accounts_user_units_known"):
        create(units="stones")
