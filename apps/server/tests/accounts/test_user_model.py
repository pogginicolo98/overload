"""The user's own fields: what a fresh account is, and what it is called."""

import pytest

from overload.accounts.models import DEFAULT_REST_SECONDS, Locale, Units, User

pytestmark = pytest.mark.django_db


def test_an_account_with_no_display_name_shows_its_username(user: User) -> None:
    """An empty display name means: show the handle.

    Storing a copy of the handle at registration would instead need a rule
    about whether renaming the account renames the displayed name, and
    nobody has decided that one.
    """
    assert user.display_name == ""
    assert str(user) == "alex"


def test_a_display_name_is_what_gets_shown(user: User) -> None:
    """Once set, it wins — and unlike the handle nothing normalises it, which
    is where the capitalisation D48 drops from the username lives now.
    """
    user.display_name = "Alex"
    user.save()

    assert str(user) == "Alex"


def test_a_new_account_starts_with_the_default_preferences(user: User) -> None:
    """A fresh account is usable without answering a single question.

    D20 makes every step after the first one optional, so the defaults are
    what most accounts will actually run on.
    """
    assert user.locale == Locale.ENGLISH
    assert user.units == Units.METRIC
    assert user.default_rest_seconds == DEFAULT_REST_SECONDS
    assert user.show_rir is True
    assert user.body_weight is None
    assert user.body_weight_follows_weigh_ins is True
