"""Cross-site request forgery on the endpoints that change something.

**This is not free with DRF.** `APIView.as_view()` wraps itself in
`csrf_exempt`, and `SessionAuthentication` then enforces CSRF only for a request
that is *already* authenticated. Signing in is precisely the request that is
not, so without the `csrf_protect` on the view a cross-site POST would be
accepted — and an attacker could sign a visitor into an account of their
choosing, then watch what they do in it.

The client here is built with `enforce_csrf_checks=True`, because Django's test
client exempts everything by default and would let all of this pass.
"""

import pytest
from django.test import Client
from django.urls import reverse

from overload.accounts.models import User

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"


@pytest.fixture
def strict() -> Client:
    """A client that checks CSRF the way a browser makes the server check it."""
    return Client(enforce_csrf_checks=True)


def test_signing_in_without_a_token_is_refused(strict: Client) -> None:
    """The login-CSRF hole, closed."""
    User.objects.create_user("alex", PASSWORD)

    response = strict.post(
        reverse("sign-in"),
        {"username_or_email": "alex", "password": PASSWORD},
        "application/json",
    )

    assert response.status_code == 403


def test_signing_in_with_the_token_from_the_cold_start_works(strict: Client) -> None:
    """The whole flow a client actually performs: ask who is signed in, get a
    401 and a token, then sign in with it. If this failed there would be no way
    to sign in at all."""
    User.objects.create_user("alex", PASSWORD)
    strict.get(reverse("current-user"))
    token = strict.cookies["csrftoken"].value

    response = strict.post(
        reverse("sign-in"),
        {"username_or_email": "alex", "password": PASSWORD},
        "application/json",
        headers={"x-csrftoken": token},
    )

    assert response.status_code == 200


def test_signing_out_without_a_token_is_refused(strict: Client) -> None:
    """Less damaging than the other direction — an attacker can only log
    somebody out — but it is the same class of hole and the same one line."""
    strict.force_login(User.objects.create_user("alex", PASSWORD))

    response = strict.post(reverse("sign-out"))

    assert response.status_code == 403
