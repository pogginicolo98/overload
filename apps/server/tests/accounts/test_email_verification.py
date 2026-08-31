"""Setting an address, and proving somebody reads it.

A verified address can be used to sign in (D20), which is why setting one asks
for the password again and why the token is signed, time-limited and usable once.
"""

from typing import TYPE_CHECKING

import pytest
from django.core import mail
from django.test import Client, override_settings
from django.urls import reverse

from overload.accounts.email_verification import VERIFY_PATH, make_token
from overload.accounts.models import User
from overload.accounts.views import (
    EMAIL_TAKEN,
    EMAIL_UNAVAILABLE,
    VERIFICATION_FAILED,
    WRONG_PASSWORD,
)

if TYPE_CHECKING:
    from django.test.client import _MonkeyPatchedWSGIResponse as Response

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"
ADDRESS = "alex@example.com"


@pytest.fixture
def user() -> User:
    """An account with no address yet."""
    return User.objects.create_user("alex", PASSWORD)


@pytest.fixture
def signed_in(client: Client, user: User) -> Client:
    """A client signed in as that account."""
    client.force_login(user)
    return client


def ask_for(
    client: Client, address: str = ADDRESS, password: str = PASSWORD
) -> Response:
    """Ask for a verification link to be sent."""
    return client.post(
        reverse("pending-email"),
        {"email": address, "password": password},
        "application/json",
    )


def token_from_the_message() -> str:
    """The token out of the link in the last message sent."""
    body = mail.outbox[-1].body
    _, _, after = body.partition(f"{VERIFY_PATH}?token=")
    return after.split()[0]


def verify(client: Client, token: str) -> Response:
    """Follow the link."""
    return client.post(reverse("verify-email"), {"token": token}, "application/json")


class TestAskingForTheLink:
    def test_sends_one_and_records_the_address_as_pending(
        self, signed_in: Client, user: User
    ) -> None:
        """202 rather than 200: what happened is that a message was handed to a
        mail server, and whether it arrives is not something the response can
        honestly claim."""
        response = ask_for(signed_in)

        assert response.status_code == 202
        assert len(mail.outbox) == 1
        assert mail.outbox[0].to == [ADDRESS]
        user.refresh_from_db()
        assert user.pending_email == ADDRESS
        assert user.email is None

    def test_the_message_carries_a_link_that_works(self, signed_in: Client) -> None:
        """Which is the only thing in it that has to be right."""
        ask_for(signed_in)

        assert verify(Client(), token_from_the_message()).status_code == 200

    def test_the_wrong_password_is_refused_and_sends_nothing(
        self, signed_in: Client, user: User
    ) -> None:
        """D20 asks for the password again on a change of email. A session that
        has been open for a year is not proof that the person holding the phone
        is its owner."""
        response = ask_for(signed_in, password="not-the-password")

        assert response.status_code == 400
        assert response.json()["fields"]["password"] == [WRONG_PASSWORD]
        assert mail.outbox == []
        user.refresh_from_db()
        assert user.pending_email is None

    def test_nobody_signed_in_is_refused(self, client: Client) -> None:
        """There is no account to attach an address to."""
        assert ask_for(client).status_code == 401

    def test_an_address_somebody_else_has_verified_is_refused(
        self, signed_in: Client
    ) -> None:
        """Not the last word — the unique index is — but it turns the common case
        into a message about a field, instead of a failure at the far end of a
        link somebody has already been sent."""
        User.objects.create_user("sam", PASSWORD, email=ADDRESS)

        response = ask_for(signed_in)

        assert response.status_code == 400
        assert response.json()["fields"]["email"] == [EMAIL_TAKEN]
        assert mail.outbox == []


class TestTheMessageItself:
    """D57: mail is the one place the server owns the words, and the language
    comes from the profile."""

    def test_is_written_in_the_language_on_the_profile(
        self, signed_in: Client, user: User
    ) -> None:
        """Somebody who set their language to Italian and received English would
        have been told, quietly, that the setting does not work."""
        user.locale = "it"
        user.save()

        ask_for(signed_in)

        assert "Conferma il tuo indirizzo" in mail.outbox[0].subject
        # A short phrase, because the template wraps at eighty columns and a
        # longer one would be asserting where the line breaks fall.
        assert "Ciao alex," in mail.outbox[0].body
        assert "Hello" not in mail.outbox[0].body

    def test_is_written_in_english_by_default(self, signed_in: Client) -> None:
        """Which is the source language, not a fallback (D7)."""
        ask_for(signed_in)

        assert "Confirm your email address" in mail.outbox[0].subject

    def test_greets_somebody_by_the_name_they_chose(
        self, signed_in: Client, user: User
    ) -> None:
        """And by their handle when they have not chosen one, which is the same
        rule the interface follows (D19)."""
        ask_for(signed_in)
        assert "Hello alex" in mail.outbox[0].body

        user.display_name = "Alex Doe"
        user.save()
        ask_for(signed_in)

        assert "Hello Alex Doe" in mail.outbox[-1].body

    def test_there_is_a_template_for_every_language_the_client_offers(self) -> None:
        """A missing one raises rather than falling back (D57), so this is what
        stops a language being added to the client and not to the mail."""
        from django.template.loader import render_to_string

        from overload.accounts.models import Locale

        for locale in Locale.values:
            for part in ("subject", "body"):
                render_to_string(
                    f"emails/verify-email.{locale}.{part}.txt",
                    {"name": "x", "link": "x", "days": 1},
                )


class TestFollowingTheLink:
    def test_makes_the_pending_address_the_verified_one(
        self, signed_in: Client, user: User
    ) -> None:
        """Which is the whole point, and what makes the address usable to sign
        in with."""
        ask_for(signed_in)

        response = verify(Client(), token_from_the_message())

        assert response.status_code == 200
        user.refresh_from_db()
        assert user.email == ADDRESS
        assert user.pending_email is None

    def test_works_without_a_session(self, signed_in: Client) -> None:
        """Somebody may well open the link in a browser that has never signed in.
        The token is what is being trusted, not the session."""
        ask_for(signed_in)

        assert verify(Client(), token_from_the_message()).status_code == 200

    def test_the_same_link_does_not_work_twice(self, signed_in: Client) -> None:
        """Single use, and it comes from the state the token names rather than
        from a row: verifying clears pending_email, so the token stops matching.
        """
        ask_for(signed_in)
        token = token_from_the_message()
        assert verify(Client(), token).status_code == 200

        second = verify(Client(), token)

        assert second.status_code == 400
        assert second.json()["code"] == VERIFICATION_FAILED

    def test_changing_your_mind_kills_the_earlier_link(
        self, signed_in: Client, user: User
    ) -> None:
        """For free, and without anything having to be revoked."""
        ask_for(signed_in, address="first@example.com")
        first = token_from_the_message()
        ask_for(signed_in, address="second@example.com")

        assert verify(Client(), first).status_code == 400
        user.refresh_from_db()
        assert user.email is None

    @pytest.mark.parametrize(
        "token", ["", "not-a-token", "eyJ1c2VyIjogIngifQ:1:made-up-signature"]
    )
    def test_a_token_we_did_not_sign_is_refused(
        self, client: Client, token: str
    ) -> None:
        """The signature is checked in constant time by django.core.signing,
        which is what D20 asks for."""
        assert verify(client, token).status_code == 400

    def test_a_token_past_its_age_is_refused(
        self, signed_in: Client, user: User
    ) -> None:
        """D20 asks for time-limited, and the signature alone is not: a signed
        payload stays valid for ever unless somebody checks how old it is.

        A negative maximum age, so that any token is past it by construction —
        which makes this an assertion that the check happens at all, rather than
        one about how many days a link should live.
        """
        ask_for(signed_in)
        token = token_from_the_message()

        with override_settings(OVERLOAD_EMAIL_TOKEN_MAX_AGE=-1):
            response = verify(Client(), token)

        assert response.status_code == 400
        assert response.json()["code"] == VERIFICATION_FAILED
        user.refresh_from_db()
        assert user.email is None

    def test_a_token_for_an_account_that_is_gone_is_refused(
        self, client: Client, user: User
    ) -> None:
        """The signature can outlive what it names."""
        token = make_token(user, ADDRESS)
        user.delete()

        assert verify(client, token).status_code == 400


def test_the_verified_address_can_then_be_used_to_sign_in(
    signed_in: Client, user: User
) -> None:
    """D20 promised this, and until now nothing could exercise it: the only way
    an address became verified was somebody writing it into the database."""
    ask_for(signed_in)
    verify(Client(), token_from_the_message())

    response = Client().post(
        reverse("sign-in"),
        {"username_or_email": ADDRESS, "password": PASSWORD},
        "application/json",
    )

    assert response.status_code == 200
    assert response.json()["username"] == "alex"


class TestWithNoProviderConfigured:
    """D20: the application degrades cleanly — the email section is unavailable
    rather than raising."""

    def test_asking_for_a_link_says_so_in_a_code(self, signed_in: Client) -> None:
        """503 and a code the client turns into a sentence, rather than a 500 or
        a message that quietly went nowhere."""
        with override_settings(OVERLOAD_EMAIL_ENABLED=False):
            response = ask_for(signed_in)

        assert response.status_code == 503
        assert response.json()["code"] == EMAIL_UNAVAILABLE

    def test_and_records_nothing(self, signed_in: Client, user: User) -> None:
        """Checked before the row is touched, so nobody is left waiting for a
        message that was never going to arrive."""
        with override_settings(OVERLOAD_EMAIL_ENABLED=False):
            ask_for(signed_in)

        user.refresh_from_db()
        assert user.pending_email is None
        assert mail.outbox == []
