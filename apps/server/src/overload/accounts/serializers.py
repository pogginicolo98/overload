"""What the account endpoints accept and return."""

from decimal import Decimal

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import MAX_REST_SECONDS, Invitation, User
from .validators import (
    USERNAME_MAX_LENGTH,
    validate_username_format,
    validate_username_no_consecutive_dots,
    validate_username_not_reserved,
)


class SignInSerializer(serializers.Serializer[dict[str, str]]):
    """Credentials. D20 asks the form for "username or email", so the field is
    named for what it holds rather than for one of the two things it accepts."""

    username_or_email = serializers.CharField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})


class UserSerializer(serializers.ModelSerializer[User]):
    """The signed-in account, as it sees itself and as it edits itself.

    One shape for reading and writing, so that the answer to a `PUT` is the same
    thing a `GET` returns and a client needs one type for both.

    Deliberately narrow: the permission flags, the password and everything Django
    keeps for its own bookkeeping are absent because no client needs them, and a
    field that is never sent cannot be leaked by a later mistake. The `version` is
    absent too — a client reads it through the `ETag` and never as a field, so
    there is one place it can come from.

    **What cannot be written here**, and why:

    - `username` — D19 allows changing it, and neither of D20's steps asks for it.
      It belongs with a settings screen that can say plainly that changing a
      handle breaks links already shared.
    - `email` and `pending_email` — the first is the *verified* address. Setting
      one means sending mail, which is its own piece of work.
    """

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "display_name",
            "email",
            "pending_email",
            "locale",
            "units",
            "default_rest_seconds",
            "show_rir",
            "body_weight",
            "body_weight_follows_weigh_ins",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "username",
            "email",
            "pending_email",
            "created_at",
        ]
        extra_kwargs = {
            # Every writable field is required, because a PUT replaces the row it
            # names (§ The API contract). Without this, a model default makes DRF
            # treat the field as optional and a PUT quietly behaves like a PATCH —
            # which would make the version the client is claiming mean less than
            # it looks like it means.
            "display_name": {"required": True, "allow_blank": True},
            "locale": {"required": True},
            "units": {"required": True},
            # The bounds are the ones the database holds (D22). They are repeated
            # here so that a value outside them is a per-field code rather than an
            # IntegrityError, which is the division of labour D22 describes: the
            # serializer produces a good message, the constraint protects the data.
            "default_rest_seconds": {
                "required": True,
                "min_value": 0,
                "max_value": MAX_REST_SECONDS,
            },
            "show_rir": {"required": True},
            "body_weight": {
                "required": True,
                "allow_null": True,
                "min_value": Decimal("0.01"),
            },
            "body_weight_follows_weigh_ins": {"required": True},
        }


class InvitationSerializer(serializers.ModelSerializer[Invitation]):
    """An invitation as its issuer sees it afterwards.

    **Without its token.** That is returned once, by the response that creates
    it, and never again: the stored form is a hash, so there is nothing here to
    return even if this wanted to.
    """

    is_usable = serializers.BooleanField(read_only=True)

    class Meta:
        model = Invitation
        fields = ["id", "created_at", "expires_at", "consumed_at", "is_usable"]
        read_only_fields = fields


class IssuedInvitationSerializer(InvitationSerializer):
    """The one response that carries the token, because it is the one moment it
    exists anywhere outside somebody's chat history."""

    token = serializers.CharField(read_only=True)

    class Meta(InvitationSerializer.Meta):
        fields = [*InvitationSerializer.Meta.fields, "token"]
        read_only_fields = fields


class RegistrationSerializer(serializers.Serializer[dict[str, str]]):
    """What D20's first step asks for, and nothing else.

    No password confirmation: it exists to catch a typing mistake, which the
    screen that collected it is the only thing in a position to do. Sending it to
    the server would put a field in the contract whose only purpose is to be
    compared to another one.
    """

    token = serializers.CharField(write_only=True)
    username = serializers.CharField(
        max_length=USERNAME_MAX_LENGTH,
        validators=[
            validate_username_format,
            validate_username_no_consecutive_dots,
            validate_username_not_reserved,
        ],
    )
    password = serializers.CharField(write_only=True)

    def validate_username(self, value: str) -> str:
        """Refuse a handle somebody already has, whatever case it was typed in.

        The lookup is lowered by the field itself (D48), so this finds `Alex` for
        `alex`. It is not the last word — the unique index is — but it is what
        turns a collision into a message about a field.
        """
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError(
                "That username is taken.", code="username_taken"
            )
        return value

    def validate_password(self, value: str) -> str:
        """Django's configured validators, so that the API and createsuperuser
        agree about what a password is."""
        try:
            validate_password(value)
        except DjangoValidationError as refused:
            raise serializers.ValidationError(
                list(refused.messages), code="password_rejected"
            ) from refused
        return value


class PendingEmailSerializer(serializers.Serializer[dict[str, str]]):
    """An address to verify, and the password that says it is really you.

    D20 asks for the password again on a change of email, inside a valid session.
    With a year-long session on a phone that lives in a gym bag, that is the
    difference between somebody finding an unlocked phone and somebody taking
    over the account — a verified address can be used to sign in.
    """

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class VerifyEmailSerializer(serializers.Serializer[dict[str, str]]):
    """The token out of the link in the message."""

    token = serializers.CharField(write_only=True)
