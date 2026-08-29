"""What User.objects.create_user and create_superuser guarantee."""

import pytest

from overload.accounts.models import User

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"


class TestCreateUser:
    def test_makes_an_ordinary_account(self) -> None:
        user = User.objects.create_user("nicolo", PASSWORD)

        assert user.is_active is True
        assert user.is_staff is False
        assert user.is_superuser is False

    def test_stores_a_password_that_verifies(self) -> None:
        user = User.objects.create_user("nicolo", PASSWORD)

        assert user.has_usable_password()
        assert user.check_password(PASSWORD)
        assert not user.check_password("something else")

    def test_leaves_an_account_with_no_password_unusable(self) -> None:
        """An invited account has none until its owner sets one (D10)."""
        user = User.objects.create_user("nicolo")

        assert not user.has_usable_password()
        assert not user.check_password("")

    def test_lowercases_the_domain_of_an_email(self) -> None:
        user = User.objects.create_user("nicolo", email="Nicolo@EXAMPLE.COM")

        assert user.email == "Nicolo@example.com"

    def test_refuses_an_account_with_no_username(self) -> None:
        with pytest.raises(ValueError, match="username"):
            User.objects.create_user("")


class TestCreateSuperuser:
    def test_grants_the_two_flags_the_admin_needs(self) -> None:
        user = User.objects.create_superuser("nicolo", PASSWORD)

        assert user.is_staff is True
        assert user.is_superuser is True

    @pytest.mark.parametrize("flag", ["is_staff", "is_superuser"])
    def test_refuses_to_create_one_without_them(self, flag: str) -> None:
        with pytest.raises(ValueError, match=flag):
            User.objects.create_superuser("nicolo", PASSWORD, **{flag: False})
