"""Rules for the username, which D19 makes a public identifier.

A handle that appears in a shared URL needs the discipline of one. The format is
also a database constraint (see ``User.Meta``), so the pattern lives here and is
used in both places rather than written twice.

Each failure carries a stable ``code``. When serializers exist, that code is
what a client translates — the sentences here are for a log and for whoever is
debugging, never for a user (§ Localization).
"""

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator

USERNAME_MAX_LENGTH = 30

# Starts and ends with an alphanumeric, so a separator can never sit at either
# edge — which also makes two characters the shortest possible username, and is
# why `me` has to be reserved below rather than being too short to register.
USERNAME_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9_.-]*[A-Za-z0-9]$"

# ASCII only, deliberately: Cyrillic and Greek both contain letters that render
# identically to Latin ones, and a handle that reads exactly like another
# person's is the point of registering it (D19).
validate_username_format = RegexValidator(
    regex=USERNAME_PATTERN,
    message=(
        "A username uses ASCII letters, digits, and _ . - between them, and "
        "starts and ends with a letter or a digit."
    ),
    code="username_invalid",
)

# Names that have to stay available for a URL, a route or the product itself.
RESERVED_USERNAMES = frozenset(
    {"admin", "api", "login", "me", "overload", "settings", "static"}
)


def validate_username_not_reserved(value: str) -> None:
    """Refuse a handle the product needs for itself."""
    if value.lower() in RESERVED_USERNAMES:
        raise ValidationError("This username is reserved.", code="username_reserved")


def validate_username_no_consecutive_dots(value: str) -> None:
    """Refuse `a..b`, which is hard to read back and easy to mistype."""
    if ".." in value:
        raise ValidationError(
            "A username cannot contain two dots in a row.",
            code="username_consecutive_dots",
        )
