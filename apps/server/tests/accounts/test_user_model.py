"""The user's own fields: what a fresh account is, and what it is called."""

import pytest

from overload.accounts.models import DEFAULT_REST_SECONDS, Locale, Units, User

pytestmark = pytest.mark.django_db


def test_an_account_with_no_display_name_shows_its_username(user: User) -> None:
    assert user.display_name == ""
    assert str(user) == "nicolo"


def test_a_display_name_is_what_gets_shown(user: User) -> None:
    user.display_name = "Nicolò"
    user.save()

    assert str(user) == "Nicolò"


def test_a_new_account_starts_with_the_default_preferences(user: User) -> None:
    assert user.locale == Locale.ENGLISH
    assert user.units == Units.METRIC
    assert user.default_rest_seconds == DEFAULT_REST_SECONDS
    assert user.show_rir is True
    assert user.body_weight is None
    assert user.body_weight_follows_weigh_ins is True
