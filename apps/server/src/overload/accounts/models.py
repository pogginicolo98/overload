"""The person the training log belongs to."""

from typing import ClassVar

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.db.models.functions import Lower

from overload.common.models import BaseModel

from .managers import UserManager
from .validators import (
    USERNAME_MAX_LENGTH,
    USERNAME_PATTERN,
    validate_username_format,
    validate_username_no_consecutive_dots,
    validate_username_not_reserved,
)

DEFAULT_REST_SECONDS = 90
# An hour of rest between two sets is not a preference, it is a typo.
MAX_REST_SECONDS = 60 * 60


class Locale(models.TextChoices):
    ENGLISH = "en", "English"
    ITALIAN = "it", "Italiano"


class Units(models.TextChoices):
    METRIC = "metric", "Metric"
    IMPERIAL = "imperial", "Imperial"


class User(BaseModel, AbstractBaseUser, PermissionsMixin):
    """An account, and the preferences that configure what its owner sees.

    **Built on ``AbstractBaseUser`` rather than ``AbstractUser``** (D19). The
    latter brings ``first_name`` and ``last_name``, and this product wants a
    single ``display_name`` — the name on a shared profile, which is not a first
    name and a surname. Inheriting the pair would leave two columns nobody
    writes and a permanent question about which field is the real name.

    **The preferences live here and not in a ``Profile``.** A one-to-one profile
    row can be missing — created by the admin, by an import script, by a test
    that bypassed the signal — and then every ``user.profile.x`` raises in
    production. These are one row per person, which exists by definition.

    **``email`` is the verified address and ``pending_email`` the one awaiting
    verification** (D20). They are two fields because a typo during an email
    change would otherwise leave the account's only recovery channel pointing at
    a mailbox that does not exist; the confirmed address keeps working until the
    new one is proved. Only the verified one is unique: two people may have the
    same address pending, and whoever verifies first takes it.
    """

    # unique=True as well as the case-insensitive constraint below, and neither
    # is redundant. This one answers the exact lookup that signing in performs;
    # the functional index cannot, and Django refuses to start without it
    # anyway, because USERNAME_FIELD has to be unique (auth.E003).
    username = models.CharField(
        max_length=USERNAME_MAX_LENGTH,
        unique=True,
        validators=[
            validate_username_format,
            validate_username_no_consecutive_dots,
            validate_username_not_reserved,
        ],
        help_text=(
            "The login and the public handle. Changing it breaks links already shared."
        ),
    )
    # Empty means: show the username. Storing a copy of it instead would raise a
    # question nobody has answered — whether renaming the account renames the
    # displayed name too — so the fallback stays a read-time decision.
    display_name = models.CharField(max_length=50, blank=True)

    # null rather than "" for both, against the usual Django advice, because a
    # unique index treats every NULL as distinct and every empty string as the
    # same value: with "" the second account without an email would be refused.
    email = models.EmailField(blank=True, null=True)  # noqa: DJ001
    pending_email = models.EmailField(blank=True, null=True)  # noqa: DJ001

    locale = models.CharField(max_length=5, choices=Locale, default=Locale.ENGLISH)
    units = models.CharField(max_length=8, choices=Units, default=Units.METRIC)
    default_rest_seconds = models.PositiveIntegerField(default=DEFAULT_REST_SECONDS)
    show_rir = models.BooleanField(default=True)
    # Frozen onto a session when the first set that depends on it is written, so
    # correcting it here never rewrites the volume of a past session.
    body_weight = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    body_weight_follows_weigh_ins = models.BooleanField(default=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = "username"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS: ClassVar[list[str]] = []

    class Meta:
        constraints = [
            # Case-insensitive, or Nicolo and nicolo become two accounts with
            # two public URLs (D19).
            models.UniqueConstraint(
                Lower("username"),
                name="accounts_user_username_unique_ci",
            ),
            models.UniqueConstraint(
                Lower("email"),
                name="accounts_user_email_unique_ci",
            ),
            # The same pattern the validator uses. A serializer protects the
            # path through the API; this protects the data against a management
            # command, an import script and a fix applied by hand at night.
            models.CheckConstraint(
                condition=models.Q(username__regex=USERNAME_PATTERN),
                name="accounts_user_username_format",
            ),
            models.CheckConstraint(
                condition=~models.Q(username__contains=".."),
                name="accounts_user_username_no_consecutive_dots",
            ),
            models.CheckConstraint(
                condition=models.Q(locale__in=Locale.values),
                name="accounts_user_locale_known",
            ),
            models.CheckConstraint(
                condition=models.Q(units__in=Units.values),
                name="accounts_user_units_known",
            ),
            # The lower bound comes from PositiveIntegerField, which Django
            # already writes as a CHECK on PostgreSQL.
            models.CheckConstraint(
                condition=models.Q(default_rest_seconds__lte=MAX_REST_SECONDS),
                name="accounts_user_default_rest_seconds_bounded",
            ),
            models.CheckConstraint(
                condition=models.Q(body_weight__isnull=True)
                | models.Q(body_weight__gt=0),
                name="accounts_user_body_weight_positive",
            ),
        ]

    def __str__(self) -> str:
        return self.display_name or self.username
