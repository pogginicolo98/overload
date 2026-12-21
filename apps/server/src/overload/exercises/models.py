"""The exercise catalog, shared by everyone on the instance.

docs/domain-model.md § Exercise catalog describes the shape and D64 the rules
around it: anyone signed in adds an exercise, and only whoever added it — or
staff — changes it afterwards, because its load mode and its muscles decide the
numbers in the history of everybody who uses it.
"""

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models.functions import Lower

from overload.common.models import BaseModel

NAME_MAX_LENGTH = 100
# What a stored name looks like once normalize_name() has been through it: no
# whitespace at either end, and single spaces between words. Two names that
# differ only in spacing would otherwise be two exercises nobody can tell apart
# in an autocomplete list.
NORMALIZED_NAME_PATTERN = r"^\S+( \S+)*$"


def normalize_name(name: str) -> str:
    """The form a name is stored and compared in.

    Every run of whitespace becomes one space, and the ends are trimmed. Case is
    kept as typed — "RDL" and "Lat machine" are how people write them — and is
    ignored only by the uniqueness check.
    """
    return " ".join(name.split())


class LoadMode(models.TextChoices):
    """What the number logged on a set means (domain-model § Load modes)."""

    TOTAL = "total", "Total"
    PER_SIDE = "per_side", "Per side"
    BODYWEIGHT = "bodyweight", "Bodyweight"
    BODYWEIGHT_PLUS = "bodyweight_plus", "Bodyweight plus load"
    BODYWEIGHT_ASSISTED = "bodyweight_assisted", "Bodyweight, assisted"


class MuscleGroup(models.TextChoices):
    """The closed list of twelve. The API sends the identifier and the client
    supplies the words, so the labels here are for the admin only."""

    CHEST = "chest", "Chest"
    BACK = "back", "Back"
    SHOULDERS = "shoulders", "Shoulders"
    BICEPS = "biceps", "Biceps"
    TRICEPS = "triceps", "Triceps"
    QUADRICEPS = "quadriceps", "Quadriceps"
    HAMSTRINGS = "hamstrings", "Hamstrings"
    GLUTES = "glutes", "Glutes"
    CALVES = "calves", "Calves"
    CORE = "core", "Core"
    FOREARMS = "forearms", "Forearms"
    NECK = "neck", "Neck"


class Role(models.TextChoices):
    PRIMARY = "primary", "Primary"
    SECONDARY = "secondary", "Secondary"


# D27: the share of a set a muscle is credited with, when nobody says otherwise.
DEFAULT_WEIGHT = {Role.PRIMARY: Decimal("1.00"), Role.SECONDARY: Decimal("0.50")}


class Exercise(BaseModel):
    """A movement, as everybody on the instance names it.

    **What is not here, on purpose** (D64). No typical increment: the step
    between two sessions is chosen each time and is already the difference
    between two logged loads. No machine: a person mostly uses the same ones,
    and a machine that is loaded differently becomes a variant with a name of
    its own rather than a second meaning of this one.

    **Held outside the database**, because a ``CHECK`` cannot follow a foreign
    key: an exercise has at least one primary muscle. The serializer and the
    admin's inline both refuse one without.
    """

    name = models.CharField(max_length=NAME_MAX_LENGTH)
    load_mode = models.CharField(max_length=20, choices=LoadMode)
    # SET_NULL rather than CASCADE: the catalog is shared, so an exercise
    # outlives the account that added it. With nobody left to own it, only
    # staff can change it.
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="exercises_created",
    )

    class Meta:
        constraints = [
            # Case-insensitive, while the column keeps the case as typed: one
            # exercise per name, whichever way somebody capitalises it.
            models.UniqueConstraint(
                Lower("name"),
                name="exercises_exercise_name_unique",
                violation_error_code="name_taken",
                violation_error_message="An exercise with this name exists.",
            ),
            models.CheckConstraint(
                condition=models.Q(name__regex=NORMALIZED_NAME_PATTERN),
                name="exercises_exercise_name_normalized",
            ),
            models.CheckConstraint(
                condition=models.Q(load_mode__in=LoadMode.values),
                name="exercises_exercise_load_mode_known",
            ),
        ]

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        """Normalise the name before validation compares it to the others.

        The serializer does the same through `normalize_name`; this is the path
        the admin takes, which would otherwise hand the constraint a name with
        a trailing space and show a server error instead of a form.
        """
        self.name = normalize_name(self.name)


class ExerciseMuscle(BaseModel):
    """A muscle group an exercise works, and how much of each set it is credited.

    Its ``version`` is never read: the muscles are part of the exercise's
    representation and are written with it, so the exercise's ``ETag`` is the
    one that covers them.
    """

    exercise = models.ForeignKey(
        Exercise, on_delete=models.CASCADE, related_name="muscles"
    )
    muscle_group = models.CharField(max_length=16, choices=MuscleGroup)
    role = models.CharField(max_length=16, choices=Role)
    weight = models.DecimalField(max_digits=3, decimal_places=2)

    class Meta:
        # One order for one version, because the ETag is strong: the same
        # version has to produce the same bytes. Primary first — "primary"
        # sorts before "secondary" — then by group.
        ordering = ["role", "muscle_group"]
        constraints = [
            models.UniqueConstraint(
                fields=["exercise", "muscle_group"],
                name="exercises_exercisemuscle_once_per_exercise",
            ),
            models.CheckConstraint(
                condition=models.Q(muscle_group__in=MuscleGroup.values),
                name="exercises_exercisemuscle_muscle_group_known",
            ),
            models.CheckConstraint(
                condition=models.Q(role__in=Role.values),
                name="exercises_exercisemuscle_role_known",
            ),
            # Above zero, or the muscle is not worked at all; at most one, or a
            # set would count for more than itself (D27).
            models.CheckConstraint(
                condition=models.Q(weight__gt=0) & models.Q(weight__lte=1),
                name="exercises_exercisemuscle_weight_bounded",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.muscle_group} ({self.role})"
