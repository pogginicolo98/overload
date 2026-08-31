"""The invitation constraints of D22, each shown refusing what it names."""

import datetime as dt

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from overload.accounts.models import Invitation, User, hash_invitation_token

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"


@pytest.fixture
def issuer() -> User:
    """Somebody who may issue invitations (D56)."""
    return User.objects.create_user("root", PASSWORD, is_staff=True)


def test_two_invitations_cannot_share_a_token(issuer: User) -> None:
    """The hash is the identity: two rows with one hash would make a link
    ambiguous, and one of the two unusable for no visible reason."""
    digest = hash_invitation_token("a-token")
    Invitation.objects.create(token_hash=digest, issued_by=issuer)

    with pytest.raises(IntegrityError, match="token_hash"):
        with transaction.atomic():
            Invitation.objects.create(token_hash=digest, issued_by=issuer)


def test_an_invitation_cannot_expire_before_it_was_issued(issuer: User) -> None:
    """A row that was never usable is not an invitation, it is a mistake — and
    one that would answer "expired" to somebody who never had a chance."""
    with pytest.raises(
        IntegrityError, match="accounts_invitation_expires_after_it_was_issued"
    ):
        with transaction.atomic():
            Invitation.objects.create(
                token_hash=hash_invitation_token("b-token"),
                issued_by=issuer,
                expires_at=timezone.now() - dt.timedelta(days=1),
            )


class TestTheConsumedColumnsAgree:
    """Half-consumed is a row nobody can read: it has been used by nobody, or
    used at no time. The database refuses both."""

    def test_a_time_without_a_person_is_refused(self, issuer: User) -> None:
        """Used, by nobody."""
        with pytest.raises(
            IntegrityError, match="accounts_invitation_consumed_pair_agree"
        ):
            with transaction.atomic():
                Invitation.objects.create(
                    token_hash=hash_invitation_token("c-token"),
                    issued_by=issuer,
                    consumed_at=timezone.now(),
                )

    def test_a_person_without_a_time_is_refused(self, issuer: User) -> None:
        """Used by somebody, at no time."""
        somebody = User.objects.create_user("alex", PASSWORD)

        with pytest.raises(
            IntegrityError, match="accounts_invitation_consumed_pair_agree"
        ):
            with transaction.atomic():
                Invitation.objects.create(
                    token_hash=hash_invitation_token("d-token"),
                    issued_by=issuer,
                    consumed_by=somebody,
                )


def test_one_account_cannot_come_from_two_invitations(issuer: User) -> None:
    """A second guard on the race: even if two invitations were somehow both
    claimed, they could not both point at the same new account."""
    alex = User.objects.create_user("alex", PASSWORD)
    now = timezone.now()
    Invitation.objects.create(
        token_hash=hash_invitation_token("e-token"),
        issued_by=issuer,
        consumed_at=now,
        consumed_by=alex,
    )

    with pytest.raises(IntegrityError, match="consumed_by"):
        with transaction.atomic():
            Invitation.objects.create(
                token_hash=hash_invitation_token("f-token"),
                issued_by=issuer,
                consumed_at=now,
                consumed_by=alex,
            )
