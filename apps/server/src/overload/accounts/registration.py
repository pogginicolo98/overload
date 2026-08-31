"""Turning an invitation into an account.

The whole of it is one function, because the interesting part is not the fields
it copies but the moment two people open the same link.
"""

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Invitation, User, hash_invitation_token


class InvitationUnusable(Exception):
    """Expired, already used, or never existed.

    One exception for all three on purpose: there is nothing to protect by
    distinguishing them, and one code a client can translate is less to get
    wrong than three (D20's refusal to disclose whether an identity exists,
    applied to a link).
    """


class UsernameTaken(Exception):
    """Somebody already has that handle, case regardless (D48)."""


def register(token: str, username: str, password: str) -> User:
    """Consume an invitation and create the account it was for.

    **The invitation is claimed by the database, not by this function.** Reading
    it, deciding it looks usable and then writing is a check-then-act race: two
    people opening the same link at the same moment both read an unused
    invitation, and both create an account from it. Instead a single conditional
    ``UPDATE`` does the claiming, and PostgreSQL re-evaluates its ``WHERE`` after
    taking the row lock — so the second one matches nothing and is refused.

    Everything is one transaction, so a username collision discovered a moment
    later rolls the claim back rather than burning the invitation.
    """
    digest = hash_invitation_token(token)
    now = timezone.now()

    claimable = Invitation.objects.filter(
        token_hash=digest, consumed_at__isnull=True, expires_at__gt=now
    )

    try:
        with transaction.atomic():
            # A cheap look before anything expensive. **This is not the
            # decision** — the conditional update below is — but hashing a
            # password costs 46 MiB and 23 ms (D51), and an unauthenticated
            # endpoint that pays that before checking the token is a way to
            # spend the server's memory with a made-up link.
            if not claimable.exists():
                raise InvitationUnusable

            user = User.objects.create_user(username, password)

            # And this is the decision. One statement sets both columns, because
            # the constraint refuses a row that has been used by nobody or at no
            # time — which is how the first version of this function was caught
            # setting consumed_at on its own. PostgreSQL re-evaluates the WHERE
            # after taking the row lock, so whoever arrives second matches
            # nothing and their whole transaction rolls back, account and all.
            #
            # update() rather than save(), to stay on the row this filter
            # describes; it bypasses BaseModel.save, so updated_at is set here.
            claimed = claimable.update(
                consumed_at=now, consumed_by=user, updated_at=now
            )
            if claimed != 1:
                raise InvitationUnusable
    except IntegrityError as collision:
        # The serializer checks the handle first, so reaching this means somebody
        # took it in between — the database is the only thing that can say so
        # without a race of its own (D22).
        raise UsernameTaken from collision

    return user
