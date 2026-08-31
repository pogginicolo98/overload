"""The admin is the only interface the user model has until a client exists."""

import pytest
from django.contrib.admin.sites import AdminSite
from django.test import Client, RequestFactory

from overload.accounts.admin import UserAdmin
from overload.accounts.models import Invitation, User, hash_invitation_token

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"


@pytest.fixture
def superuser() -> User:
    """An account allowed to change anything in the admin."""
    return User.objects.create_superuser("root", PASSWORD)


@pytest.fixture
def signed_in(client: Client, superuser: User) -> Client:
    """A test client already signed in as a superuser."""
    client.force_login(superuser)
    return client


def test_the_list_of_users_opens(signed_in: Client, user: User) -> None:
    """The page the admin exists for renders, with the account on it.

    Until a client exists this is the only way to look at the data at all.
    """
    response = signed_in.get("/admin/accounts/user/")

    assert response.status_code == 200
    assert b"alex" in response.content


def test_an_existing_user_opens(signed_in: Client, user: User) -> None:
    """Renders every fieldset, which is where a mistyped field name shows up."""
    response = signed_in.get(f"/admin/accounts/user/{user.pk}/change/")

    assert response.status_code == 200


def test_the_form_for_a_new_user_opens(signed_in: Client) -> None:
    """The add form renders.

    It is the form that hashes a password rather than storing what was
    typed, which is why the admin uses it instead of a plain model form.
    """
    response = signed_in.get("/admin/accounts/user/add/")

    assert response.status_code == 200


def test_the_admin_is_closed_to_someone_not_signed_in(client: Client) -> None:
    """An anonymous request is sent to the login page and shown nothing.

    The admin is an authentication boundary, not a URL nobody guesses.
    """
    response = client.get("/admin/accounts/user/")

    assert response.status_code == 302
    assert "/admin/login/" in response.headers["Location"]


class TestGrantingPermissions:
    """A staff account that can edit users must not be able to promote itself.

    Without this, "can look at the data" is one checkbox away from "can do
    anything", and the checkbox is on a page that account is allowed to open.
    """

    def admin_for(self, user: User) -> tuple[UserAdmin, object]:
        """The UserAdmin as it behaves for a request made by this account."""
        request = RequestFactory().get("/")
        request.user = user
        return UserAdmin(User, AdminSite()), request

    @pytest.mark.parametrize(
        "field", ["is_superuser", "is_staff", "groups", "user_permissions"]
    )
    def test_a_staff_user_cannot_edit_the_permission_fields(self, field: str) -> None:
        """Every field that grants power is read-only for a non-superuser.

        The page is one they are allowed to open, so the protection has to be
        on the fields rather than on access to the page.
        """
        staff = User.objects.create_user("helper", PASSWORD, is_staff=True)
        user_admin, request = self.admin_for(staff)

        assert field in user_admin.get_readonly_fields(request)  # type: ignore[arg-type]

    def test_a_superuser_can(self, superuser: User) -> None:
        """A superuser keeps the ability to grant it.

        Otherwise the first administrator would also be the last.
        """
        user_admin, request = self.admin_for(superuser)

        readonly = user_admin.get_readonly_fields(request)  # type: ignore[arg-type]
        assert "is_superuser" not in readonly

    def test_the_record_fields_are_read_only_for_everyone(
        self, superuser: User
    ) -> None:
        """The key, the timestamps and the version are the model's to write.

        Editing one by hand would make the row lie about itself, and the
        version in particular is what a client's ETag is compared against.
        """
        user_admin, request = self.admin_for(superuser)

        readonly = user_admin.get_readonly_fields(request)  # type: ignore[arg-type]
        assert {"created_at", "updated_at", "version", "last_login"} <= set(readonly)


class TestInvitationsInTheAdmin:
    """The admin is for looking at invitations, not for making them."""

    def test_the_list_opens(self, signed_in: Client, superuser: User) -> None:
        """Which is the question it answers: who did I invite, and did they
        arrive."""
        Invitation.objects.create(
            token_hash=hash_invitation_token("a-token"), issued_by=superuser
        )

        response = signed_in.get("/admin/accounts/invitation/")

        assert response.status_code == 200

    def test_one_of_them_opens(self, signed_in: Client, superuser: User) -> None:
        """Renders every field, which is where a mistyped name shows up."""
        invitation = Invitation.objects.create(
            token_hash=hash_invitation_token("b-token"), issued_by=superuser
        )

        response = signed_in.get(f"/admin/accounts/invitation/{invitation.pk}/change/")

        assert response.status_code == 200

    def test_the_form_for_a_new_one_is_refused(self, signed_in: Client) -> None:
        """Issuing has to go through the API, which is the only thing that
        generates a token and hands it over exactly once. An admin form would
        create a row whose token nobody has."""
        response = signed_in.get("/admin/accounts/invitation/add/")

        assert response.status_code == 403
