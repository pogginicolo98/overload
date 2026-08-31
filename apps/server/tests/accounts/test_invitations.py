"""Issuing, listing and revoking an invitation — all of it staff only (D56)."""

import pytest
from django.test import Client
from django.urls import reverse

from overload.accounts.models import Invitation, User, hash_invitation_token

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"


@pytest.fixture
def staff() -> User:
    """Somebody who runs the instance."""
    return User.objects.create_user("root", PASSWORD, is_staff=True)


@pytest.fixture
def signed_in(client: Client, staff: User) -> Client:
    """A client signed in as that account."""
    client.force_login(staff)
    return client


class TestIssuing:
    def test_answers_with_a_token(self, signed_in: Client) -> None:
        """The token exists in this response and nowhere else afterwards."""
        response = signed_in.post(reverse("invitations"))

        assert response.status_code == 201
        assert response.json()["token"]

    def test_stores_only_a_hash_of_it(self, signed_in: Client) -> None:
        """An unconsumed invitation is a credential, so a database that leaks
        must not hand over a way in (D56). What is stored is a digest, and the
        check is that it matches the token that was handed out — which also
        proves the two are not simply unrelated."""
        token = signed_in.post(reverse("invitations")).json()["token"]

        invitation = Invitation.objects.get()
        assert invitation.token_hash == hash_invitation_token(token)
        assert token not in invitation.token_hash

    def test_the_token_never_appears_again(self, signed_in: Client) -> None:
        """Not in the list, not anywhere. Losing it means issuing another."""
        signed_in.post(reverse("invitations"))

        listed = signed_in.get(reverse("invitations")).json()

        assert len(listed) == 1
        assert "token" not in listed[0]
        assert listed[0]["is_usable"] is True

    def test_records_who_issued_it(self, signed_in: Client, staff: User) -> None:
        """So that a link can be traced back to whoever handed it out."""
        signed_in.post(reverse("invitations"))

        assert Invitation.objects.get().issued_by == staff


class TestOnlyStaffMayReachAnyOfIt:
    """D56. The flag grants nothing the Django admin did not already give, so
    this is the existing boundary rather than a new one — but it is a boundary,
    and § Security asks for it to be checked on every endpoint."""

    @pytest.fixture
    def ordinary(self, client: Client) -> Client:
        """A client signed in as somebody who does not run the instance."""
        client.force_login(User.objects.create_user("alex", PASSWORD))
        return client

    def test_an_ordinary_account_cannot_issue(self, ordinary: Client) -> None:
        """The one that matters: minting accounts."""
        assert ordinary.post(reverse("invitations")).status_code == 403

    def test_an_ordinary_account_cannot_list(self, ordinary: Client) -> None:
        """Nothing to see, and saying so is cheaper than filtering."""
        assert ordinary.get(reverse("invitations")).status_code == 403

    def test_nobody_signed_in_gets_401(self, client: Client) -> None:
        """401 and not 403: the client has to tell "sign in" from "not yours"."""
        response = client.get(reverse("invitations"))

        assert response.status_code == 401
        assert response.json()["code"] == "not_authenticated"


class TestSomebodyElsesInvitations:
    """Two staff accounts do not share a list. § Security asks for the check
    against the requesting user, not for whatever the caller asked for."""

    @pytest.fixture
    def other_invitation(self) -> Invitation:
        """One issued by a different staff account."""
        other = User.objects.create_user("other", PASSWORD, is_staff=True)
        return Invitation.objects.create(
            token_hash=hash_invitation_token("somebody-elses"), issued_by=other
        )

    def test_are_not_listed(
        self, signed_in: Client, other_invitation: Invitation
    ) -> None:
        """Even to another staff account."""
        assert signed_in.get(reverse("invitations")).json() == []

    def test_cannot_be_revoked(
        self, signed_in: Client, other_invitation: Invitation
    ) -> None:
        """404 rather than 403, which would confirm that the row exists."""
        response = signed_in.delete(reverse("invitation", args=[other_invitation.pk]))

        assert response.status_code == 404
        assert Invitation.objects.filter(pk=other_invitation.pk).exists()


def test_revoking_an_invitation_makes_its_link_stop_working(
    signed_in: Client,
) -> None:
    """The point of being able to revoke one: a link sent to the wrong person."""
    issued = signed_in.post(reverse("invitations")).json()
    token = issued["token"]
    assert signed_in.get(reverse("invitation-check", args=[token])).status_code == 200

    assert (
        signed_in.delete(reverse("invitation", args=[issued["id"]])).status_code == 204
    )

    assert signed_in.get(reverse("invitation-check", args=[token])).status_code == 404
