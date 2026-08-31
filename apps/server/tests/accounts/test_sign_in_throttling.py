"""The rate limits on signing in (D20, D52).

Every request here is refused before it reaches the view, which is also why
these tests are quick: a body with no password fails validation *after*
throttling, so the counters move without an Argon2 hash being computed.
"""

import pytest
from django.test import Client
from django.urls import reverse

from overload.accounts.models import User
from overload.accounts.throttling import (
    SignInAddressThrottle,
    SignInHandleHourThrottle,
    SignInHandleMinuteThrottle,
)

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"


@pytest.fixture
def url() -> str:
    """The sign-in address."""
    return reverse("sign-in")


def attempt(client: Client, url: str, handle: str, password: str = "wrong") -> int:
    """One sign-in attempt, returning only its status."""
    return client.post(
        url,
        {"username_or_email": handle, "password": password},
        "application/json",
    ).status_code


def test_the_configured_rates_are_the_ones_d20_asked_for() -> None:
    """Two windows per handle and one per address, asserted rather than
    described: D20 requires the limit from the first release, and a rate that
    quietly became `1000/min` would leave every test below still passing."""
    assert SignInHandleMinuteThrottle().rate == "5/min"
    assert SignInHandleHourThrottle().rate == "30/hour"
    assert SignInAddressThrottle().rate == "20/min"


def test_attempts_against_one_account_are_cut_off(client: Client, url: str) -> None:
    """The account being guessed at is what needs protecting, and it needs it
    however many addresses the guesses come from."""
    User.objects.create_user("alex", PASSWORD)

    for _ in range(5):
        assert attempt(client, url, "alex") == 401

    assert attempt(client, url, "alex") == 429


def test_the_refusal_says_when_to_come_back(client: Client, url: str) -> None:
    """A client that has to guess how long to wait either gives up or hammers."""
    for _ in range(5):
        attempt(client, url, "alex")

    response = client.post(
        url, {"username_or_email": "alex", "password": "wrong"}, "application/json"
    )

    assert response.status_code == 429
    assert response.json()["code"] == "throttled"
    assert "Retry-After" in response.headers


def test_an_unknown_handle_is_counted_too(client: Client, url: str) -> None:
    """Otherwise the limit could be walked around by guessing at an account
    that does not exist yet, and the hash computed for timing (D20) would be
    free to an attacker and not to the server."""
    for _ in range(5):
        assert attempt(client, url, "nobody") == 401

    assert attempt(client, url, "nobody") == 429


def test_one_account_being_locked_does_not_lock_another(
    client: Client, url: str
) -> None:
    """The counters are per handle, so somebody else being attacked cannot keep
    you out of your own account — which a single global limit would allow."""
    for _ in range(5):
        attempt(client, url, "alex")
    assert attempt(client, url, "alex") == 429

    assert attempt(client, url, "sam") == 401


def test_attempts_from_one_address_are_cut_off_whatever_they_claim_to_be(
    client: Client, url: str
) -> None:
    """The other axis. Spreading guesses across handles defeats the per-handle
    limit, and this is what it runs into instead.

    The bodies carry no password, so each attempt is refused by validation after
    being counted — twenty cheap requests rather than twenty Argon2 hashes.
    """
    for n in range(20):
        assert (
            client.post(
                url, {"username_or_email": f"handle{n}"}, "application/json"
            ).status_code
            == 400
        )

    assert (
        client.post(
            url, {"username_or_email": "handle99"}, "application/json"
        ).status_code
        == 429
    )
