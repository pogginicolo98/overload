"""The person the training log belongs to."""

import datetime as dt
import hashlib
import secrets
from typing import ClassVar

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone

from overload.common.fields import LowercaseCharField, LowercaseEmailField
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

    **The handle and both addresses are stored in lower case** (D48), so that
    one spelling of a handle exists rather than two that must be compared
    carefully. What a person capitalises is carried by ``display_name``, which
    nothing normalises.
    """

    # A plain unique index is a case-insensitive one on a column that can only
    # hold lower case (D48), and Django requires USERNAME_FIELD to be unique
    # anyway (auth.E003). The validators still accept a capital letter: what
    # somebody types is normalised, not refused.
    username = LowercaseCharField(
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
    email = LowercaseEmailField(blank=True, null=True, unique=True)
    pending_email = LowercaseEmailField(blank=True, null=True)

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
            # The field lowercases every write and every lookup, and these
            # keep the database from believing it (D48). Without them a path
            # that went around the field — raw SQL, a restored dump — could
            # store a second account differing only in case, which is the one
            # thing the whole arrangement exists to prevent. A NULL address
            # satisfies a CHECK, so the optional fields need no exception.
            models.CheckConstraint(
                condition=models.Q(username=Lower("username")),
                name="accounts_user_username_lowercase",
            ),
            models.CheckConstraint(
                condition=models.Q(email=Lower("email")),
                name="accounts_user_email_lowercase",
            ),
            models.CheckConstraint(
                condition=models.Q(pending_email=Lower("pending_email")),
                name="accounts_user_pending_email_lowercase",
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


def new_invitation_token() -> str:
    """A token nobody is going to guess.

    256 bits from the system's random source. Enough that brute force is not a
    strategy against it, which matters because the token is the whole boundary:
    holding one is the only thing standing between somebody and an account on
    this instance.
    """
    return secrets.token_urlsafe(32)


def hash_invitation_token(token: str) -> str:
    """The form the token is stored in.

    A single SHA-256, and deliberately not the password hasher. Argon2 exists to
    make guessing a *low*-entropy secret expensive, and pays 46 MiB per attempt
    for it (D51). A token with 256 bits of entropy has nothing to guess, so the
    slow hash would buy nothing and cost that much on every lookup.
    """
    return hashlib.sha256(token.encode()).hexdigest()


def default_invitation_expiry() -> dt.datetime:
    return timezone.now() + dt.timedelta(days=settings.OVERLOAD_INVITATION_DAYS)


class Invitation(BaseModel):
    """A single-use way in, issued by somebody who runs the instance.

    **The token is stored hashed and returned exactly once**, when the invitation
    is created. An unconsumed invitation is a credential, and a database that
    leaks should not hand over a way in — the same reasoning D18 applies to the
    per-device tokens it plans. The cost is that the link cannot be asked for
    again, which is acceptable because issuing another one is free.

    **Only ``is_staff`` may issue one** (D56). That grants nothing the flag did
    not already carry, since the Django admin creates accounts directly.

    Its ``version`` from ``BaseModel`` is never read: an invitation is created
    and consumed, never edited from a client, so no ``If-Match`` is ever compared
    against it. It is there because § Conventions says every model inherits that
    base, and one model with a different shape costs more than one unused column.
    """

    token_hash = models.CharField(max_length=64, unique=True, editable=False)
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="invitations_issued",
    )
    expires_at = models.DateTimeField(default=default_invitation_expiry)

    # Set together, in one conditional update, by whoever wins the race to use
    # this invitation. Never written by anything that read them first.
    consumed_at = models.DateTimeField(null=True, blank=True)
    consumed_by = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invitation",
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(expires_at__gt=models.F("created_at")),
                name="accounts_invitation_expires_after_it_was_issued",
            ),
            # Either it has been used and both columns say so, or it has not and
            # neither does. One without the other is a row that cannot be read.
            models.CheckConstraint(
                condition=models.Q(consumed_at__isnull=True, consumed_by__isnull=True)
                | models.Q(consumed_at__isnull=False, consumed_by__isnull=False),
                name="accounts_invitation_consumed_pair_agree",
            ),
        ]

    def __str__(self) -> str:
        return (
            f"invitation from {self.issued_by_id} expiring {self.expires_at:%Y-%m-%d}"
        )

    @property
    def is_usable(self) -> bool:
        """Whether it would be accepted right now.

        Only for showing somebody the state of their own invitations. **Never
        for deciding whether to consume one** — that is a check-then-act race,
        and the database settles it instead (see `consume`).
        """
        return self.consumed_at is None and self.expires_at > timezone.now()
