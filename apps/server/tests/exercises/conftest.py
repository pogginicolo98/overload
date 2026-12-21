"""The people the catalog tests need: whoever adds an exercise, somebody else
on the same instance, and staff."""

import pytest
from django.test import Client

from overload.accounts.models import User

PASSWORD = "an-ordinary-passphrase-42"


@pytest.fixture
def author(db: None) -> User:
    """The account that adds the exercises under test."""
    return User.objects.create_user("alex", PASSWORD)


@pytest.fixture
def someone_else(db: None) -> User:
    """Another account on the same instance, sharing the catalog."""
    return User.objects.create_user("sam", PASSWORD)


@pytest.fixture
def staff(db: None) -> User:
    """An account that runs the instance (D56)."""
    return User.objects.create_user("root", PASSWORD, is_staff=True)


def signed_in_as(user: User) -> Client:
    """A client of its own, signed in, so a test can hold several at once."""
    client = Client()
    client.force_login(user)
    return client
