"""POST /api/v1/auth/sign-out/."""

import pytest
from django.test import Client
from django.urls import reverse

from overload.accounts.models import User

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"


def test_signing_out_ends_the_session(client: Client) -> None:
    """The cookie left in the browser has to stop being worth anything, which
    means the server forgets the session rather than the client forgetting the
    cookie."""
    client.force_login(User.objects.create_user("alex", PASSWORD))

    response = client.post(reverse("sign-out"))

    assert response.status_code == 204
    assert client.get(reverse("current-user")).status_code == 401


def test_signing_out_when_nobody_is_signed_in_is_refused(client: Client) -> None:
    """Not an error worth special handling, but it must not be a way to reach a
    view that assumes a user: every endpoint is closed unless it says otherwise
    (§ Security)."""
    response = client.post(reverse("sign-out"))

    assert response.status_code == 401
