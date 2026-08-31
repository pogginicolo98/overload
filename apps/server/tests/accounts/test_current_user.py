"""GET /api/v1/me/ — the first request a client makes, signed in or not."""

import pytest
from django.test import Client
from django.urls import reverse

from overload.accounts.models import User

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"


@pytest.fixture
def url() -> str:
    """The address of the current user. `me` is a reserved username (D19), so
    no account can ever occupy it by registering."""
    return reverse("current-user")


def test_nobody_signed_in_gets_401_and_not_403(client: Client, url: str) -> None:
    """The distinction a client cannot do without.

    DRF answers 403 by default, because no authenticator offers a
    WWW-Authenticate header and the specification reserves 401 for responses
    that carry one. But 401 means "show the login form" and 403 means "you are
    signed in and this is not yours", and a client that cannot tell them apart
    has to guess which screen to render.
    """
    response = client.get(url)

    assert response.status_code == 401
    assert response.json()["code"] == "not_authenticated"


def test_the_csrf_cookie_is_set_even_when_nobody_is_signed_in(
    client: Client, url: str
) -> None:
    """This is how the client gets a token at a cold start.

    Signing in is a POST and is CSRF-protected, so without a token from
    somewhere the first sign-in could never be made. The 401 that greets a cold
    start is what makes it possible.
    """
    response = client.get(url)

    assert "csrftoken" in response.cookies


def test_a_signed_in_account_gets_itself(client: Client, url: str) -> None:
    """Identity and preferences in one request, which is what a client needs
    before it can render anything at all."""
    user = User.objects.create_user("alex", PASSWORD, email="alex@example.com")
    client.force_login(user)

    body = client.get(url).json()

    assert body["id"] == str(user.pk)
    assert body["username"] == "alex"
    assert body["email"] == "alex@example.com"
    assert body["locale"] == "en"
    assert body["units"] == "metric"
    assert body["default_rest_seconds"] == 90
    assert body["show_rir"] is True


def test_the_answer_carries_nothing_a_client_has_no_use_for(
    client: Client, url: str
) -> None:
    """Narrow on purpose: the password hash, the permission flags and Django's
    own bookkeeping are absent because nothing needs them, and a field that is
    never sent cannot be leaked by a later mistake."""
    client.force_login(User.objects.create_user("alex", PASSWORD))

    body = client.get(url).json()

    assert not {"password", "is_staff", "is_superuser", "last_login"} & set(body)
