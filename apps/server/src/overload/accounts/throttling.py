"""Rate limits on signing in (D20).

Two identities are counted, because they answer different attacks. The address
stops one machine hammering the endpoint; the submitted handle stops one account
being guessed at from many addresses, which a per-address limit never sees.

The counters live in the database (D52), so a limit means the same thing however
many Gunicorn workers are running.
"""

import hashlib
from typing import Any

from rest_framework.request import Request
from rest_framework.throttling import SimpleRateThrottle


class SignInAddressThrottle(SimpleRateThrottle):
    """Attempts from one address, whoever they claim to be."""

    scope = "sign_in_address"

    def get_cache_key(self, request: Request, view: Any) -> str | None:
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }


class _SubmittedHandleThrottle(SimpleRateThrottle):
    """Attempts against one account, from wherever they come.

    The handle is hashed before it becomes a key. A cache key here is a row in
    PostgreSQL, and a username or an email address written into it would be
    personal data stored somewhere nothing needs it (§ Security). A digest
    counts just as well.
    """

    def get_cache_key(self, request: Request, view: Any) -> str | None:
        # request.data is whatever the body parsed to, and a JSON array parses
        # to a list. Reaching for .get on one would raise inside the throttle,
        # which is to say before any view could turn it into a 400.
        body = request.data if isinstance(request.data, dict) else {}
        submitted = body.get("username_or_email")
        if not isinstance(submitted, str) or not submitted.strip():
            # Nothing to count against. The address throttle still applies, so
            # an empty body is not a way around the limit.
            return None
        digest = hashlib.sha256(submitted.strip().lower().encode()).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": digest}


class SignInHandleMinuteThrottle(_SubmittedHandleThrottle):
    """The burst: someone at a keyboard, or a script."""

    scope = "sign_in_username_minute"


class SignInHandleHourThrottle(_SubmittedHandleThrottle):
    """The long game.

    A per-minute limit on its own still allows thousands of guesses a day
    against one account, and with Argon2 (D51) each of them costs the server
    46 MiB whether or not it is right.
    """

    scope = "sign_in_username_hour"


class _AddressThrottle(SimpleRateThrottle):
    """Attempts from one address, for an endpoint with nothing else to count.

    Signing in also counts the handle being presented, because an account is
    worth protecting on its own. A token is not: there is no small space to
    guess at, so the only thing worth limiting is how fast one address may try.
    """

    def get_cache_key(self, request: Request, view: Any) -> str | None:
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }


class RegisterThrottle(_AddressThrottle):
    """Registering is something a person does once."""

    scope = "register_address"


class InvitationCheckThrottle(_AddressThrottle):
    """Opening a link is something a person does a handful of times."""

    scope = "invitation_check_address"


class PendingEmailThrottle(_AddressThrottle):
    """Setting an address checks a password, which makes this both a way to
    guess one from inside a session and a way to spend 46 MiB per attempt."""

    scope = "pending_email_address"


class VerifyEmailThrottle(_AddressThrottle):
    """Following a link is something a person does once."""

    scope = "verify_email_address"
