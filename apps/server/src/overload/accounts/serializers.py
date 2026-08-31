"""What the account endpoints accept and return."""

from rest_framework import serializers

from .models import User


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
