"""Proving that somebody reads the address they gave.

A verified address can be used to sign in (D20), so it is a credential in
everything but name — which is why setting one asks for the password again, and
why the token that confirms it is signed, time-limited and usable once.
"""

from django.conf import settings
from django.core import signing
from django.core.mail import EmailMessage
from django.template.loader import render_to_string

from .models import User

# Namespaces the signature, so a token minted for this purpose cannot be
# presented to another one that also uses django.core.signing.
SALT = "overload.accounts.email-verification"

# The address the link lands on. It is a route of the web client rather than of
# this application: the client reads the token out of the query string and posts
# it back. Kept here because a link in an email is the one thing the server has
# to know about where the client lives.
VERIFY_PATH = "/verify-email"


class VerificationFailed(Exception):
    """The token was not signed by us, has expired, or no longer matches.

    One exception for all three, because there is nothing to gain by telling
    whoever presented it which — and the third is what makes a token usable once.
    """


class EmailUnavailable(Exception):
    """No provider is configured, so there is nothing to send with (D20)."""


def email_available() -> bool:
    """Whether there is anything to send with (D20).

    Derived from the backend rather than being a flag of its own, so the two
    cannot disagree: no provider configured means the dummy backend, which
    accepts a message and drops it.
    """
    return bool(settings.OVERLOAD_EMAIL_ENABLED)


def make_token(user: User, address: str) -> str:
    """A token that proves this account asked to verify this address.

    **Single-use without a table.** The address is inside the payload, and
    verifying clears `pending_email` — so the same token stops matching anything
    and a replay fails. Changing the pending address kills every token issued for
    the previous one, for free. That is the shape Django's own password-reset
    tokens use: validity tied to state the operation changes, rather than to a row
    somebody has to remember to write and later clean up.
    """
    return signing.dumps({"user": str(user.pk), "email": address}, salt=SALT)


def read_token(token: str) -> tuple[str, str]:
    """The account and address a token names, or `VerificationFailed`.

    The signature check inside `django.core.signing` compares in constant time,
    which is what D20 asks for; nothing here needs to do it again.
    """
    try:
        payload = signing.loads(
            token, salt=SALT, max_age=settings.OVERLOAD_EMAIL_TOKEN_MAX_AGE
        )
    except signing.BadSignature as bad:
        raise VerificationFailed from bad

    if not isinstance(payload, dict):
        raise VerificationFailed
    account, address = payload.get("user"), payload.get("email")
    if not isinstance(account, str) or not isinstance(address, str):
        raise VerificationFailed
    return account, address


def verification_link(user: User, address: str) -> str:
    """The link to put in the message."""
    base = settings.OVERLOAD_PUBLIC_URL.rstrip("/")
    return f"{base}{VERIFY_PATH}?token={make_token(user, address)}"


def send_verification(user: User, address: str) -> None:
    """Render the message in the recipient's language and send it.

    A missing template raises rather than falling back to English (D57): somebody
    who set their language to Italian and received English would have been told,
    quietly, that the setting does not work.
    """
    if not email_available():
        raise EmailUnavailable

    context = {
        "name": user.display_name or user.username,
        "link": verification_link(user, address),
        "days": settings.OVERLOAD_EMAIL_TOKEN_MAX_AGE // (60 * 60 * 24),
    }
    subject = render_to_string(
        f"emails/verify-email.{user.locale}.subject.txt", context
    ).strip()
    body = render_to_string(f"emails/verify-email.{user.locale}.body.txt", context)

    EmailMessage(subject=subject, body=body, to=[address]).send()


def confirm(token: str) -> User:
    """Move a pending address to being the verified one.

    Everything that can refuse this refuses it the same way. The one check worth
    naming is the last: the address in the token has to still be the one the
    account is waiting on, which is what stops a second use and what makes
    changing your mind cancel the old link.
    """
    account, address = read_token(token)

    try:
        user = User.objects.get(pk=account)
    except (User.DoesNotExist, ValueError, TypeError) as gone:
        raise VerificationFailed from gone

    if user.pending_email != address:
        raise VerificationFailed

    user.email = address
    user.pending_email = None
    user.save(update_fields=["email", "pending_email"])
    return user
