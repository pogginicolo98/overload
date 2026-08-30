"""The behaviour every stored row inherits from common.models.BaseModel.

BaseModel is abstract, so it is exercised through User — the only concrete model
that inherits it today. When a second one exists, these tests keep testing the
base rather than the user: nothing here touches a field User declares itself.
"""

import datetime as dt

import pytest

from overload.accounts.models import User

pytestmark = pytest.mark.django_db


def test_primary_key_is_a_uuid_version_7(user: User) -> None:
    """Not version 4: the key reaches shared URLs and API payloads, and a
    sequential integer would tell everyone how many people use the
    instance (D19).
    """
    assert user.id.version == 7


def test_keys_sort_in_the_order_the_rows_were_created() -> None:
    """The reason for v7 over v4: a key ordered by time keeps the index compact."""
    created = [User.objects.create_user(f"user{n}") for n in range(5)]

    assert sorted(created, key=lambda u: u.id) == created


def test_timestamps_are_set_when_the_row_is_created(user: User) -> None:
    """Both are written by the database's clock on insert, so a row can
    always say when it appeared without anyone remembering to set it.
    """
    assert user.created_at is not None
    assert user.updated_at is not None
    assert user.updated_at - user.created_at < dt.timedelta(seconds=1)


def test_version_starts_at_one(user: User) -> None:
    """A row that has been written once is at version one, so the first ETag
    a client ever sees is not a special case.
    """
    assert user.version == 1


def test_version_counts_each_write(user: User) -> None:
    """Every save moves it, which is what lets a stale write be recognised as
    stale rather than merely different.
    """
    user.display_name = "Alex"
    user.save()
    assert user.version == 2

    user.display_name = "Alex Doe"
    user.save()
    assert user.version == 3


def test_version_is_a_number_after_saving_not_an_expression(user: User) -> None:
    """The F expression has to be resolved, or the caller reads back a query."""
    user.save()

    assert isinstance(user.version, int)
    user.refresh_from_db()
    assert user.version == 2


def test_version_counts_a_write_that_names_its_fields(user: User) -> None:
    """update_fields must be widened, or the increment is silently skipped."""
    user.display_name = "Alex"
    user.save(update_fields=["display_name"])

    user.refresh_from_db()
    assert user.version == 2
    assert user.display_name == "Alex"


def test_updated_at_moves_on_a_write_that_names_its_fields(user: User) -> None:
    """auto_now only fires for a field being saved, so it has to be added too."""
    before = user.updated_at

    user.display_name = "Alex"
    user.save(update_fields=["display_name"])

    user.refresh_from_db()
    assert user.updated_at > before


def test_created_at_does_not_move_when_the_row_is_updated(user: User) -> None:
    """Correcting a session months later must not make it look recent."""
    created = user.created_at

    user.display_name = "Alex"
    user.save()

    user.refresh_from_db()
    assert user.created_at == created


def test_two_writers_racing_each_other_do_not_lose_a_version(user: User) -> None:
    """The increment happens in the database, not in Python.

    Both copies were loaded when the row was at version 1. Reading the value
    into Python and adding one would have both of them write 2, and a client
    holding the ETag for version 2 would then be told its write was current
    when it was not — which is the whole point of the field.
    """
    first = User.objects.get(pk=user.pk)
    second = User.objects.get(pk=user.pk)
    assert first.version == second.version == 1

    first.display_name = "one"
    first.save()
    second.display_name = "two"
    second.save()

    user.refresh_from_db()
    assert user.version == 3
