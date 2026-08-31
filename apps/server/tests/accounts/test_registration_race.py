"""Two people opening the same link at the same moment.

This is the reason `register` claims the invitation with a conditional update
instead of reading it, deciding it looks usable and then writing. It is also the
one property in this feature that a sequential test cannot establish, so it gets
a test that really runs two of them at once.

**The window is wide enough to be real.** Both threads pass the cheap existence
check, then spend about twenty-three milliseconds inside the transaction hashing
a password (D51) before either reaches the update. A check-then-act
implementation has both of them creating an account in that gap, which is what
this catches.
"""

import threading

import pytest
from django.db import connection

from overload.accounts.models import Invitation, User, hash_invitation_token
from overload.accounts.registration import InvitationUnusable, register

PASSWORD = "an-ordinary-passphrase-42"
TOKEN = "one-link-two-people"


@pytest.mark.django_db(transaction=True)
def test_one_invitation_produces_exactly_one_account() -> None:
    """Whoever arrives second is refused, and their account is rolled back."""
    issuer = User.objects.create_user("root", PASSWORD, is_staff=True)
    Invitation.objects.create(token_hash=hash_invitation_token(TOKEN), issued_by=issuer)

    both_ready = threading.Barrier(2)
    outcomes: list[str] = []
    recording = threading.Lock()

    def attempt(username: str) -> None:
        both_ready.wait()
        try:
            register(TOKEN, username, PASSWORD)
            outcome = "created"
        except InvitationUnusable:
            outcome = "refused"
        except Exception as unexpected:
            outcome = f"raised {type(unexpected).__name__}"
        finally:
            # Each thread has a connection of its own, and leaving it open holds
            # the test database against the truncation that follows.
            connection.close()
        with recording:
            outcomes.append(outcome)

    racers = [
        threading.Thread(target=attempt, args=(username,))
        for username in ("alex", "sam")
    ]
    for racer in racers:
        racer.start()
    for racer in racers:
        racer.join(timeout=30)

    assert sorted(outcomes) == ["created", "refused"], outcomes
    assert User.objects.filter(username__in=["alex", "sam"]).count() == 1

    invitation = Invitation.objects.get()
    assert invitation.consumed_by is not None
    assert invitation.consumed_by.username in {"alex", "sam"}
