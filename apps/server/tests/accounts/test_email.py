"""The two address fields of D20, and what is unique about which.

`email` is the verified address; `pending_email` is the one waiting to be
proved. Keeping them apart is what stops a typo during an email change from
leaving an account's only recovery channel pointing at a mailbox nobody reads.
"""

import pytest
from django.db import IntegrityError, transaction

from overload.accounts.models import User

pytestmark = pytest.mark.django_db


def test_several_accounts_can_have_no_email() -> None:
    """An email is optional (D20), so absence must not collide with absence.

    This is why the column is NULL rather than "": a unique index treats every
    NULL as distinct and every empty string as the same value, so with "" the
    second account without an address would be refused.
    """
    User.objects.create_user("alex")
    User.objects.create_user("sam")

    assert User.objects.filter(email__isnull=True).count() == 2


def test_the_same_verified_address_twice_is_refused() -> None:
    """A verified address identifies one account, since D20 lets it stand in
    for the username when signing in.
    """
    User.objects.create_user("alex", email="a@example.com")

    with pytest.raises(IntegrityError, match="accounts_user_email_key"):
        with transaction.atomic():
            User.objects.create_user("sam", email="a@example.com")


def test_the_same_verified_address_in_another_case_is_refused() -> None:
    """The whole address is lowered, local part included (D48), so the plain
    unique index catches this without a functional one."""
    User.objects.create_user("alex", email="Alex@Example.com")

    with pytest.raises(IntegrityError, match="accounts_user_email_key"):
        with transaction.atomic():
            User.objects.create_user("sam", email="alex@example.com")


def test_two_accounts_may_have_the_same_address_pending() -> None:
    """One of them mistyped it. Verifying is what resolves the claim, and only
    the first to verify can take the address — the constraint above sees to
    that. Refusing the second here would instead let anyone block an address
    they do not own from ever being registered."""
    User.objects.create_user("alex", pending_email="a@example.com")
    User.objects.create_user("sam", pending_email="a@example.com")

    assert User.objects.filter(pending_email="a@example.com").count() == 2
