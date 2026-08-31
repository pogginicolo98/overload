"""PUT /api/v1/me/ — D20's second and third steps.

The header protocol is tested in tests/common/test_conditional.py. What is here
is the fields: which of them a person may write, which the server keeps to
itself, and what each refusal says.
"""

from decimal import Decimal
from typing import TYPE_CHECKING

import pytest
from django.test import Client
from django.urls import reverse

from overload.accounts.models import MAX_REST_SECONDS, User

if TYPE_CHECKING:
    from django.test.client import _MonkeyPatchedWSGIResponse as Response

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"
WRITABLE = [
    "display_name",
    "locale",
    "units",
    "default_rest_seconds",
    "show_rir",
    "body_weight",
    "body_weight_follows_weigh_ins",
]


@pytest.fixture
def url() -> str:
    """The current user's address."""
    return reverse("current-user")


@pytest.fixture
def signed_in(client: Client) -> Client:
    """A client signed in as an ordinary account."""
    client.force_login(User.objects.create_user("alex", PASSWORD))
    return client


def replace(client: Client, url: str, **changes: object) -> Response:
    """Put the profile back with some fields changed, presenting the current tag.

    Read first, because a `PUT` replaces what it addresses and the client is
    expected to have the whole thing — which it does, from `GET`.
    """
    current = client.get(url)
    body = {field: current.json()[field] for field in WRITABLE}
    body.update(changes)
    return client.put(
        url, body, "application/json", headers={"if-match": current.headers["ETag"]}
    )


class TestWhatCanBeWritten:
    def test_the_display_name(self, signed_in: Client, url: str) -> None:
        """D20's second step, and the one field of it that needs no email."""
        assert replace(signed_in, url, display_name="Alex Doe").status_code == 200

        assert User.objects.get().display_name == "Alex Doe"

    def test_clearing_the_display_name_goes_back_to_the_handle(
        self, signed_in: Client, url: str
    ) -> None:
        """Empty means "show the username", which is a decision the server keeps
        (D19) — so an empty string has to be accepted rather than refused."""
        replace(signed_in, url, display_name="Alex Doe")

        assert replace(signed_in, url, display_name="").status_code == 200
        assert str(User.objects.get()) == "alex"

    def test_the_preferences_of_the_third_step(
        self, signed_in: Client, url: str
    ) -> None:
        """Units, rest, and whether to show RIR: the things that configure what
        somebody sees rather than what they are given (D12)."""
        response = replace(
            signed_in,
            url,
            locale="it",
            units="imperial",
            default_rest_seconds=120,
            show_rir=False,
        )

        assert response.status_code == 200
        user = User.objects.get()
        assert (user.locale, user.units) == ("it", "imperial")
        assert (user.default_rest_seconds, user.show_rir) == (120, False)

    def test_the_body_weight(self, signed_in: Client, url: str) -> None:
        """It is frozen onto a session when the first set that needs it is
        written, so correcting it here never rewrites a past session."""
        assert replace(signed_in, url, body_weight="72.40").status_code == 200

        assert User.objects.get().body_weight == Decimal("72.40")

    def test_having_no_body_weight(self, signed_in: Client, url: str) -> None:
        """It is optional: the application asks once, at the moment a set needs
        it, and until then there is nothing to store."""
        replace(signed_in, url, body_weight="72.40")

        assert replace(signed_in, url, body_weight=None).status_code == 200
        assert User.objects.get().body_weight is None


class TestWhatCannotBeWritten:
    """Sending one of these changes nothing. DRF drops a read-only field rather
    than refusing the request, which is the behaviour a client wants — it can put
    back exactly what it read."""

    @pytest.mark.parametrize(
        ("field", "attempt"),
        [
            ("username", "someone-else"),
            ("email", "alex@example.com"),
            ("pending_email", "alex@example.com"),
        ],
    )
    def test_is_ignored(
        self, signed_in: Client, url: str, field: str, attempt: str
    ) -> None:
        """The handle belongs to a settings screen that can warn about shared
        links (D19); an address needs mail sent before it means anything (D20)."""
        before = getattr(User.objects.get(), field)

        assert replace(signed_in, url, **{field: attempt}).status_code == 200

        assert getattr(User.objects.get(), field) == before

    def test_the_version_is_not_a_field(self, signed_in: Client, url: str) -> None:
        """A client reads it through the ETag and never as a field, so there is
        one place it can come from and one thing to keep right."""
        assert "version" not in signed_in.get(url).json()


class TestWhatIsRefused:
    def test_a_body_missing_a_writable_field(self, signed_in: Client, url: str) -> None:
        """A PUT replaces the resource it addresses. Letting a field be omitted
        would make it a PATCH wearing a PUT's verb, and would make the version the
        request claims mean less than it looks like it means."""
        current = signed_in.get(url)
        body = {field: current.json()[field] for field in WRITABLE}
        del body["show_rir"]

        response = signed_in.put(
            url, body, "application/json", headers={"if-match": current.headers["ETag"]}
        )

        assert response.status_code == 400
        assert response.json()["fields"]["show_rir"] == ["required"]

    def test_a_rest_beyond_the_bound(self, signed_in: Client, url: str) -> None:
        """The database would refuse it too (D22). The serializer is what turns
        that into a message about a field instead of an IntegrityError."""
        response = replace(signed_in, url, default_rest_seconds=MAX_REST_SECONDS + 1)

        assert response.status_code == 400
        assert response.json()["fields"]["default_rest_seconds"] == ["max_value"]

    def test_a_negative_rest(self, signed_in: Client, url: str) -> None:
        """Same on the other side."""
        response = replace(signed_in, url, default_rest_seconds=-1)

        assert response.json()["fields"]["default_rest_seconds"] == ["min_value"]

    @pytest.mark.parametrize("weight", ["0", "-1.5"])
    def test_a_body_weight_that_is_not_a_weight(
        self, signed_in: Client, url: str, weight: str
    ) -> None:
        """A bad one would distort the volume of every bodyweight exercise it is
        later frozen onto — a wrong number stored silently, which is the worst
        failure this product has."""
        response = replace(signed_in, url, body_weight=weight)

        assert response.status_code == 400
        assert response.json()["fields"]["body_weight"] == ["min_value"]

    @pytest.mark.parametrize(
        ("field", "value"), [("locale", "de"), ("units", "stones")]
    )
    def test_a_choice_nobody_offered(
        self, signed_in: Client, url: str, field: str, value: str
    ) -> None:
        """The client sends an identifier and the words come from its catalogue
        (D7), so an identifier nobody knows is a refusal and not a fallback."""
        response = replace(signed_in, url, **{field: value})

        assert response.status_code == 400
        assert response.json()["fields"][field] == ["invalid_choice"]


def test_a_patch_is_not_offered(signed_in: Client, url: str) -> None:
    """One way to write a resource, so there is one thing to reason about when a
    version is being claimed."""
    assert signed_in.patch(url, {}, "application/json").status_code == 405


def test_nobody_can_write_anybody_else(client: Client, url: str) -> None:
    """There is no address for another person's profile, which is a stronger form
    of the check § Security asks for than a filter that could be written wrongly.
    """
    alex = User.objects.create_user("alex", PASSWORD)
    sam = User.objects.create_user("sam", PASSWORD)
    client.force_login(alex)

    replace(client, url, display_name="Alex Doe")

    sam.refresh_from_db()
    assert sam.display_name == ""
