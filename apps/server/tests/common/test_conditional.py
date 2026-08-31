"""The conditional reads and writes of D24, through the one view that has them.

`/api/v1/me/` is the only writable resource so far, so it is what exercises the
mixin. Nothing here touches a field the user model declares: what is being tested
is the header protocol, and it will be the same protocol for every writable view
that comes after.
"""

from typing import TYPE_CHECKING

import pytest
from django.test import Client
from django.urls import reverse

from overload.accounts.models import User
from overload.common.conditional import PRECONDITION_FAILED, PRECONDITION_REQUIRED

if TYPE_CHECKING:
    from django.test.client import _MonkeyPatchedWSGIResponse as Response

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"


@pytest.fixture
def url() -> str:
    """The current user's address."""
    return reverse("current-user")


@pytest.fixture
def signed_in(client: Client) -> Client:
    """A client signed in as an ordinary account."""
    client.force_login(User.objects.create_user("alex", PASSWORD))
    return client


def profile(client: Client, url: str) -> dict[str, object]:
    """The profile as it stands, for putting back with one field changed."""
    body: dict[str, object] = client.get(url).json()
    for read_only in ("id", "username", "email", "pending_email", "created_at"):
        body.pop(read_only, None)
    return body


def put(client: Client, url: str, body: dict[str, object], tag: str | None) -> Response:
    """Replace the profile, presenting `tag` unless it is None."""
    headers = {} if tag is None else {"if-match": tag}
    return client.put(url, body, "application/json", headers=headers)


class TestReading:
    def test_carries_a_tag(self, signed_in: Client, url: str) -> None:
        """Which is what a client keeps so it can ask again cheaply, and what it
        has to send back before it may write."""
        response = signed_in.get(url)

        assert response.headers["ETag"] == '"1"'

    def test_answers_304_when_the_client_already_has_that_version(
        self, signed_in: Client, url: str
    ) -> None:
        """D24 says this is worth more than the writes: the session prefetch will
        be the largest request this product makes, and reopening the application
        on a gym connection should cost a header exchange."""
        tag = signed_in.get(url).headers["ETag"]

        response = signed_in.get(url, headers={"if-none-match": tag})

        assert response.status_code == 304
        assert response.content == b""
        assert response.headers["ETag"] == tag

    def test_answers_with_the_body_when_the_version_has_moved(
        self, signed_in: Client, url: str
    ) -> None:
        """A stale tag is not a match, and the client gets the row."""
        stale = '"0"'

        response = signed_in.get(url, headers={"if-none-match": stale})

        assert response.status_code == 200
        assert response.json()["username"] == "alex"


class TestWriting:
    def test_without_a_precondition_is_refused_with_428(
        self, signed_in: Client, url: str
    ) -> None:
        """This is what makes the check the contract rather than something each
        client opts into. HTTP has a status meaning "this request must carry a
        precondition", so a client that omits one is told."""
        response = put(signed_in, url, profile(signed_in, url), tag=None)

        assert response.status_code == 428
        assert response.json()["code"] == PRECONDITION_REQUIRED

    def test_with_a_wildcard_is_refused_too(self, signed_in: Client, url: str) -> None:
        """`If-Match: *` is valid HTTP meaning "any current version", and that is
        precisely the opt-out D24 declines to offer: two characters and the check
        is gone."""
        response = put(signed_in, url, profile(signed_in, url), tag="*")

        assert response.status_code == 428

    def test_with_a_stale_precondition_is_refused_with_412(
        self, signed_in: Client, url: str
    ) -> None:
        """And nothing is written, which is the whole point."""
        body = profile(signed_in, url)
        body["display_name"] = "Should not be saved"

        response = put(signed_in, url, body, tag='"0"')

        assert response.status_code == 412
        assert response.json()["code"] == PRECONDITION_FAILED
        assert User.objects.get().display_name == ""

    def test_with_the_current_precondition_writes(
        self, signed_in: Client, url: str
    ) -> None:
        """The ordinary case."""
        body = profile(signed_in, url)
        body["display_name"] = "Alex Doe"

        response = put(signed_in, url, body, tag=signed_in.get(url).headers["ETag"])

        assert response.status_code == 200
        assert response.json()["display_name"] == "Alex Doe"
        assert User.objects.get().display_name == "Alex Doe"

    def test_answers_with_the_tag_the_write_produced(
        self, signed_in: Client, url: str
    ) -> None:
        """Not the one presented. A client that had to fetch the row again to
        find out its new version would pay a round trip for something the server
        already knew."""
        before = signed_in.get(url).headers["ETag"]
        body = profile(signed_in, url)

        response = put(signed_in, url, body, tag=before)

        assert response.headers["ETag"] != before
        assert response.headers["ETag"] == '"2"'

    def test_that_tag_can_be_used_immediately(
        self, signed_in: Client, url: str
    ) -> None:
        """Which is the proof it is the version the write produced rather than a
        guess: a second write with it has to be accepted."""
        body = profile(signed_in, url)
        first = put(signed_in, url, body, tag=signed_in.get(url).headers["ETag"])

        second = put(signed_in, url, body, tag=first.headers["ETag"])

        assert second.status_code == 200


def test_signing_in_does_not_move_the_tag(client: Client, url: str) -> None:
    """`version` counts changes to the *resource*, not touches to the row.

    Django writes `last_login` with `save()`, which would increment the version
    and move the tag — so signing in on a phone would make a profile write queued
    in a browser fail with 412, over a change nobody can see. `last_login` is
    written with `update()` instead, which does not go through `save()`.
    """
    user = User.objects.create_user("alex", PASSWORD)
    client.force_login(user)
    before = client.get(url).headers["ETag"]

    Client().post(
        reverse("sign-in"),
        {"username_or_email": "alex", "password": PASSWORD},
        "application/json",
    )

    assert client.get(url).headers["ETag"] == before
    user.refresh_from_db()
    assert user.last_login is not None


def test_two_clients_editing_one_row_cannot_overwrite_each_other(
    client: Client, url: str
) -> None:
    """The scenario D24 exists for.

    A phone leaves the gym with a queued write while the same row is edited from
    a browser. Both read version 1; the browser writes; the phone reconnects and
    replays. Without the precondition the phone's older values would win silently.
    """
    user = User.objects.create_user("alex", PASSWORD)
    phone, browser = Client(), Client()
    phone.force_login(user)
    browser.force_login(user)

    tag_both_read = phone.get(url).headers["ETag"]
    assert browser.get(url).headers["ETag"] == tag_both_read

    from_browser = profile(browser, url)
    from_browser["display_name"] = "Edited in the browser"
    assert put(browser, url, from_browser, tag=tag_both_read).status_code == 200

    from_phone = profile(phone, url)
    from_phone["display_name"] = "Queued on the phone"
    replayed = put(phone, url, from_phone, tag=tag_both_read)

    assert replayed.status_code == 412
    assert User.objects.get().display_name == "Edited in the browser"
