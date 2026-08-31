"""What the account endpoints accept and return."""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Invitation, User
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
    """The signed-in account, as it sees itself.

    Read-only, and deliberately narrow: the permissions flags, the password and
    everything Django keeps for its own bookkeeping are absent because no client
    needs them, and a field that is not sent cannot be leaked.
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
        read_only_fields = fields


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
