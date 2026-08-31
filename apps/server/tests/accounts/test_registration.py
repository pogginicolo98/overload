"""POST /api/v1/auth/register/ — D20's first step, after which the account works."""

import datetime as dt
import time
from typing import TYPE_CHECKING

import pytest
from django.test import Client

if TYPE_CHECKING:
    # Only in the stubs, not in Django, so importing it at run time breaks
    # collection. Python 3.14 evaluates annotations lazily, so the name below is
    # never looked up.
    from django.test.client import _MonkeyPatchedWSGIResponse as Response
from django.urls import reverse
from django.utils import timezone

from overload.accounts.models import Invitation, User, hash_invitation_token
from overload.accounts.views import ALREADY_SIGNED_IN, INVITATION_UNUSABLE

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"
TOKEN = "a-token-somebody-was-sent"


@pytest.fixture
def url() -> str:
    """Where registering happens."""
    return reverse("register")


@pytest.fixture
def issuer() -> User:
    """The account that runs the instance."""
    return User.objects.create_user("root", PASSWORD, is_staff=True)


@pytest.fixture
def invitation(issuer: User) -> Invitation:
    """A usable invitation whose token is `TOKEN`."""
    return Invitation.objects.create(
        token_hash=hash_invitation_token(TOKEN), issued_by=issuer
    )


def register(client: Client, url: str, **overrides: str) -> Response:
    """Post a registration, with the usual body unless told otherwise.

    The response type is django-stubs' private name for what the test client
    returns. `HttpResponse` is the public one and has no `json()`, so annotating
    with it types the helper correctly and every caller wrongly.
    """
    body = {"token": TOKEN, "username": "alex", "password": PASSWORD, **overrides}
    return client.post(url, body, "application/json")


class TestSuccess:
    def test_creates_the_account_and_signs_it_in(
        self, client: Client, url: str, invitation: Invitation
    ) -> None:
        """D20: after this step the account exists and works."""
        response = register(client, url)

        assert response.status_code == 201
        assert response.json()["username"] == "alex"
        created = User.objects.get(username="alex")
        assert client.session.get("_auth_user_id") == str(created.pk)

    def test_the_new_account_is_an_ordinary_one(
        self, client: Client, url: str, invitation: Invitation
    ) -> None:
        """It must not inherit anything from whoever invited it. An account that
        arrived with is_staff could mint more accounts, from one leaked link."""
        register(client, url)

        created = User.objects.get(username="alex")
        assert created.is_staff is False
        assert created.is_superuser is False
        assert created.is_active is True

    def test_records_who_used_the_invitation(
        self, client: Client, url: str, invitation: Invitation
    ) -> None:
        """So that an account can be traced back to the link it came from."""
        register(client, url)

        invitation.refresh_from_db()
        assert invitation.consumed_by == User.objects.get(username="alex")
        assert invitation.consumed_at is not None
        assert invitation.is_usable is False

    def test_the_password_works_afterwards(
        self, client: Client, url: str, invitation: Invitation
    ) -> None:
        """The account is usable on the next visit and not only on this one."""
        register(client, url)
        client.post(reverse("sign-out"))

        response = client.post(
            reverse("sign-in"),
            {"username_or_email": "alex", "password": PASSWORD},
            "application/json",
        )

        assert response.status_code == 200


class TestTheInvitation:
    """Expired, used and unknown answer alike: there is nothing to protect by
    distinguishing them, and one code is less to get wrong than three."""

    def test_a_link_cannot_be_used_twice(
        self, client: Client, url: str, invitation: Invitation
    ) -> None:
        """Single use is the whole point of an invitation."""
        assert register(client, url).status_code == 201

        second = register(Client(), url, username="sam")

        assert second.status_code == 404
        assert second.json()["code"] == INVITATION_UNUSABLE
        assert User.objects.filter(username="sam").exists() is False

    def test_an_expired_link_is_refused(self, client: Client, url: str) -> None:
        """D10 gives an invitation an expiry so a link forgotten in a chat does
        not stay a way in for ever.

        By waiting, rather than by writing a past expiry or patching a clock:
        the constraint refuses a row that expired before it was issued, so an
        expired invitation cannot be *stored* — the only way to have one is for
        time to pass, which is also the only way it happens in production.
        """
        expiry = dt.timedelta(milliseconds=300)
        Invitation.objects.create(
            token_hash=hash_invitation_token(TOKEN),
            issued_by=User.objects.create_user("root2", PASSWORD, is_staff=True),
            expires_at=timezone.now() + expiry,
        )
        time.sleep(expiry.total_seconds() + 0.1)

        response = register(client, url)

        assert response.status_code == 404
        assert response.json()["code"] == INVITATION_UNUSABLE

    def test_a_token_nobody_issued_is_refused_the_same_way(
        self, client: Client, url: str
    ) -> None:
        """Identically, so that guessing tells nobody they were close."""
        response = register(client, url, token="never-existed")

        assert response.status_code == 404
        assert response.json()["code"] == INVITATION_UNUSABLE

    def test_a_failed_registration_does_not_burn_the_invitation(
        self, client: Client, url: str, invitation: Invitation
    ) -> None:
        """The claim and the account are one transaction, so a handle refused a
        moment later rolls the claim back. Otherwise a typo would cost the link.
        """
        assert register(client, url, username="admin").status_code == 400

        invitation.refresh_from_db()
        assert invitation.is_usable is True
        assert register(client, url).status_code == 201


class TestTheBody:
    def test_a_reserved_handle_is_refused(
        self, client: Client, url: str, invitation: Invitation
    ) -> None:
        """The rules of D19 apply here as they do to createsuperuser, or the two
        would disagree about what a handle is."""
        response = register(client, url, username="admin")

        assert response.status_code == 400
        assert response.json()["fields"]["username"] == ["username_reserved"]

    def test_a_malformed_handle_is_refused(
        self, client: Client, url: str, invitation: Invitation
    ) -> None:
        """A public identifier needs the discipline of one."""
        response = register(client, url, username="_alex")

        assert response.json()["fields"]["username"] == ["username_invalid"]

    def test_a_handle_somebody_already_has_is_refused(
        self, client: Client, url: str, invitation: Invitation
    ) -> None:
        """Whatever case it was typed in (D48)."""
        User.objects.create_user("alex", PASSWORD)

        response = register(client, url, username="ALEX")

        assert response.status_code == 400
        assert response.json()["fields"]["username"] == ["username_taken"]

    def test_a_password_django_refuses_is_refused(
        self, client: Client, url: str, invitation: Invitation
    ) -> None:
        """The configured validators apply, so the API and createsuperuser agree
        about what a password is."""
        response = register(client, url, password="1234")

        assert response.status_code == 400
        assert "password" in response.json()["fields"]

    @pytest.mark.parametrize("missing", ["token", "username", "password"])
    def test_an_incomplete_body_is_refused(
        self, client: Client, url: str, invitation: Invitation, missing: str
    ) -> None:
        """With the field named, since that is what a form highlights."""
        body = {"token": TOKEN, "username": "alex", "password": PASSWORD}
        del body[missing]

        response = client.post(url, body, "application/json")

        assert response.status_code == 400
        assert missing in response.json()["fields"]


def test_somebody_already_signed_in_cannot_register(
    client: Client, url: str, invitation: Invitation, issuer: User
) -> None:
    """Consuming a link while signed in would create a second account and swap
    the session under somebody without saying so."""
    client.force_login(issuer)

    response = register(client, url)

    assert response.status_code == 409
    assert response.json()["code"] == ALREADY_SIGNED_IN
    assert User.objects.filter(username="alex").exists() is False
