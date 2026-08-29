"""What User.objects.create_user and create_superuser guarantee."""

import pytest

from overload.accounts.models import User

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"


class TestCreateUser:
    def test_makes_an_ordinary_account(self) -> None:
        """create_user grants nothing: neither the staff nor the superuser flag."""
        user = User.objects.create_user("alex", PASSWORD)

        assert user.is_active is True
        assert user.is_staff is False
        assert user.is_superuser is False

    def test_stores_a_password_that_verifies(self) -> None:
        """The password round-trips and a different one does not.

        Both halves are needed: a check that always returns true would pass
        the first assertion on its own.
        """
        user = User.objects.create_user("alex", PASSWORD)

        assert user.has_usable_password()
        assert user.check_password(PASSWORD)
        assert not user.check_password("something else")

    def test_leaves_an_account_with_no_password_unusable(self) -> None:
        """An invited account has none until its owner sets one (D10)."""
        user = User.objects.create_user("alex")

        assert not user.has_usable_password()
        assert not user.check_password("")

    def test_refuses_an_account_with_no_username(self) -> None:
        """A row with an empty handle would be unreachable and unlistable.

        The database refuses it too, through the format constraint; this is
        the layer that gives the caller a sentence instead of an IntegrityError.
        """
        with pytest.raises(ValueError, match="username"):
            User.objects.create_user("")


class TestCreateSuperuser:
    def test_grants_the_two_flags_the_admin_needs(self) -> None:
        """is_staff opens the admin and is_superuser grants every permission."""
        user = User.objects.create_superuser("alex", PASSWORD)

        assert user.is_staff is True
        assert user.is_superuser is True

    @pytest.mark.parametrize("flag", ["is_staff", "is_superuser"])
    def test_refuses_to_create_one_without_them(self, flag: str) -> None:
        """A superuser missing one of its flags is a contradiction.

        Creating a quietly ordinary account instead would be worse than the
        error, because whoever asked would believe they had an administrator.
        """
        with pytest.raises(ValueError, match=flag):
            User.objects.create_superuser("alex", PASSWORD, **{flag: False})
