"""Fixtures shared by the whole suite."""

import pytest

from overload.accounts.models import User

PASSWORD = "an-ordinary-passphrase-42"


@pytest.fixture
def user(db: None) -> User:
    """A saved, ordinary account."""
    return User.objects.create_user("nicolo", PASSWORD)
