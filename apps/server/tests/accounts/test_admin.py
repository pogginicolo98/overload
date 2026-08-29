"""The admin is the only interface the user model has until a client exists."""

import pytest
from django.contrib.admin.sites import AdminSite
from django.test import Client, RequestFactory

from overload.accounts.admin import UserAdmin
from overload.accounts.models import User

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"


@pytest.fixture
def superuser() -> User:
    return User.objects.create_superuser("root", PASSWORD)


@pytest.fixture
def signed_in(client: Client, superuser: User) -> Client:
    client.force_login(superuser)
    return client


def test_the_list_of_users_opens(signed_in: Client, user: User) -> None:
    response = signed_in.get("/admin/accounts/user/")

    assert response.status_code == 200
    assert b"nicolo" in response.content


def test_an_existing_user_opens(signed_in: Client, user: User) -> None:
    """Renders every fieldset, which is where a mistyped field name shows up."""
    response = signed_in.get(f"/admin/accounts/user/{user.pk}/change/")

    assert response.status_code == 200


def test_the_form_for_a_new_user_opens(signed_in: Client) -> None:
    response = signed_in.get("/admin/accounts/user/add/")

    assert response.status_code == 200


def test_the_admin_is_closed_to_someone_not_signed_in(client: Client) -> None:
    response = client.get("/admin/accounts/user/")

    assert response.status_code == 302
    assert "/admin/login/" in response.headers["Location"]


class TestGrantingPermissions:
    """A staff account that can edit users must not be able to promote itself.

    Without this, "can look at the data" is one checkbox away from "can do
    anything", and the checkbox is on a page that account is allowed to open.
    """

    def admin_for(self, user: User) -> tuple[UserAdmin, object]:
        request = RequestFactory().get("/")
        request.user = user
        return UserAdmin(User, AdminSite()), request

    @pytest.mark.parametrize(
        "field", ["is_superuser", "is_staff", "groups", "user_permissions"]
    )
    def test_a_staff_user_cannot_edit_the_permission_fields(self, field: str) -> None:
        staff = User.objects.create_user("helper", PASSWORD, is_staff=True)
        user_admin, request = self.admin_for(staff)

        assert field in user_admin.get_readonly_fields(request)  # type: ignore[arg-type]

    def test_a_superuser_can(self, superuser: User) -> None:
        user_admin, request = self.admin_for(superuser)

        readonly = user_admin.get_readonly_fields(request)  # type: ignore[arg-type]
        assert "is_superuser" not in readonly

    def test_the_record_fields_are_read_only_for_everyone(
        self, superuser: User
    ) -> None:
        user_admin, request = self.admin_for(superuser)

        readonly = user_admin.get_readonly_fields(request)  # type: ignore[arg-type]
        assert {"created_at", "updated_at", "version", "last_login"} <= set(readonly)
