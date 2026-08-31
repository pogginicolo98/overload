"""POST /api/v1/auth/sign-in/ — the endpoint everything else waits behind."""

import statistics
import time

import pytest
from django.core.cache import cache
from django.test import Client
from django.urls import reverse

from overload.accounts.models import User
from overload.accounts.views import INVALID_CREDENTIALS

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"


@pytest.fixture
def url() -> str:
    """The sign-in address, resolved rather than written out, so a path change
    is a failure here and not a silent 404 in a client."""
    return reverse("sign-in")


@pytest.fixture
def account() -> User:
    """An ordinary account with a verified email address."""
    return User.objects.create_user("alex", PASSWORD, email="alex@example.com")


class TestSuccess:
    def test_a_username_and_a_password_start_a_session(
        self, client: Client, url: str, account: User
    ) -> None:
        """The whole point: after this the cookie is worth something."""
        response = client.post(
            url, {"username_or_email": "alex", "password": PASSWORD}, "application/json"
        )

        assert response.status_code == 200
        assert response.json()["username"] == "alex"
        assert client.session.get("_auth_user_id") == str(account.pk)

    def test_a_verified_email_works_in_place_of_the_username(
        self, client: Client, url: str, account: User
    ) -> None:
        """D20 asks the form for "username or email", and the two spaces cannot
        overlap: a username cannot contain @ and an address must."""
        response = client.post(
            url,
            {"username_or_email": "alex@example.com", "password": PASSWORD},
            "application/json",
        )

        assert response.status_code == 200
        assert response.json()["username"] == "alex"

    def test_either_of_them_in_the_wrong_case_still_works(
        self, client: Client, url: str, account: User
    ) -> None:
        """D48 stores both columns in lower case and the fields lower a lookup,
        so nobody is locked out by their own capital letter."""
        response = client.post(
            url,
            {"username_or_email": "ALEX@Example.COM", "password": PASSWORD},
            "application/json",
        )

        assert response.status_code == 200

    def test_the_session_lasts_about_a_year(
        self, client: Client, url: str, account: User
    ) -> None:
        """D18 wants a long session, because this is an application opened when
        somebody goes to the gym. It is set on the session rather than through
        SESSION_COOKIE_AGE, so the admin keeps Django's two weeks."""
        client.post(
            url, {"username_or_email": "alex", "password": PASSWORD}, "application/json"
        )

        assert client.session.get_expiry_age() > 60 * 60 * 24 * 300

    def test_the_session_key_changes(
        self, client: Client, url: str, account: User
    ) -> None:
        """Session fixation: a key an attacker planted before the sign-in must
        not be the one the account ends up using."""
        client.get(reverse("current-user"))
        before = client.session.session_key

        client.post(
            url, {"username_or_email": "alex", "password": PASSWORD}, "application/json"
        )

        assert client.session.session_key != before

    def test_the_answer_does_not_carry_the_password_or_the_flags(
        self, client: Client, url: str, account: User
    ) -> None:
        """A field that is not sent cannot be leaked, and no client needs these."""
        response = client.post(
            url, {"username_or_email": "alex", "password": PASSWORD}, "application/json"
        )

        body = response.json()
        assert "password" not in body
        assert "is_staff" not in body
        assert "is_superuser" not in body


class TestFailure:
    """D20: signing in never reveals whether an identity exists."""

    def test_a_wrong_password_is_refused_with_401(
        self, client: Client, url: str, account: User
    ) -> None:
        """401 and not 403. DRF answers 403 to a failed authentication because
        no authenticator offers a WWW-Authenticate header; a client needs the
        distinction more, since 401 means "show the login form"."""
        response = client.post(
            url, {"username_or_email": "alex", "password": "wrong"}, "application/json"
        )

        assert response.status_code == 401
        assert response.json()["code"] == INVALID_CREDENTIALS

    def test_an_unknown_handle_is_refused_identically(
        self, client: Client, url: str, account: User
    ) -> None:
        """The same code and the same sentence as a wrong password.

        Two different codes would hand anyone who asked the list of who has an
        account on this instance.
        """
        wrong_password = client.post(
            url, {"username_or_email": "alex", "password": "wrong"}, "application/json"
        )
        unknown_handle = client.post(
            url,
            {"username_or_email": "nobody", "password": "wrong"},
            "application/json",
        )

        assert unknown_handle.status_code == wrong_password.status_code
        assert unknown_handle.json() == wrong_password.json()

    def test_an_unknown_handle_takes_about_as_long_as_a_wrong_password(
        self, client: Client, url: str, account: User
    ) -> None:
        """The other half of not disclosing an identity, and the half that is
        easy to lose.

        A backend that returns early when the account does not exist answers in
        about a millisecond, while a wrong password costs a full Argon2 hash —
        twenty-odd milliseconds (D51). That ratio is measurable from anywhere in
        the world. The bound below is deliberately generous: the real difference
        is either about 1x, or about 20x.
        """

        def median_ms(handle: str) -> float:
            timings = []
            for attempt in range(5):
                cache.clear()  # or the rate limiter answers instead of the backend
                start = time.perf_counter()
                client.post(
                    url,
                    {
                        "username_or_email": f"{handle}{attempt}"
                        if handle == "nobody"
                        else handle,
                        "password": "wrong",
                    },
                    "application/json",
                )
                timings.append((time.perf_counter() - start) * 1000)
            return statistics.median(timings)

        known = median_ms("alex")
        unknown = median_ms("nobody")

        slower, faster = max(known, unknown), min(known, unknown)
        assert slower < faster * 3, f"known {known:.0f} ms, unknown {unknown:.0f} ms"

    def test_an_inactive_account_cannot_sign_in(
        self, client: Client, url: str, account: User
    ) -> None:
        """Deactivating an account has to end the ability to use it, or it is
        only a label."""
        account.is_active = False
        account.save()

        response = client.post(
            url, {"username_or_email": "alex", "password": PASSWORD}, "application/json"
        )

        assert response.status_code == 401

    def test_an_account_with_no_usable_password_cannot_sign_in(
        self, client: Client, url: str
    ) -> None:
        """An invited account has no password until its owner sets one (D10),
        and until then no string may be accepted as one."""
        User.objects.create_user("sam")

        response = client.post(
            url, {"username_or_email": "sam", "password": ""}, "application/json"
        )

        assert response.status_code in (400, 401)


class TestTheBody:
    @pytest.mark.parametrize("body", ["[]", '"a string"', "17"])
    def test_a_body_that_is_not_an_object_is_refused_and_not_a_crash(
        self, client: Client, url: str, body: str
    ) -> None:
        """The rate limiter reads a field out of the body before any view runs,
        so a body that is not an object has to be survivable there — otherwise
        the answer is a 500 and the attempt is never even counted."""
        response = client.post(url, body, "application/json")

        assert response.status_code == 400
        assert response.json()["code"] == "validation_failed"

    @pytest.mark.parametrize(
        "payload",
        [
            {},
            {"username_or_email": "alex"},
            {"password": PASSWORD},
            {"username_or_email": "", "password": PASSWORD},
        ],
    )
    def test_an_incomplete_body_is_refused_with_the_error_envelope(
        self, client: Client, url: str, payload: dict[str, str]
    ) -> None:
        """§ The API contract: a code the client translates, a detail for the
        log, and a per-field map of codes. The field names are what a form
        highlights, so they have to be in the answer."""
        response = client.post(url, payload, "application/json")

        assert response.status_code == 400
        body = response.json()
        assert body["code"] == "validation_failed"
        assert isinstance(body["detail"], str)
        assert set(body["fields"]) <= {"username_or_email", "password"}
        assert body["fields"]
