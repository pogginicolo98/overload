"""What the catalog endpoints accept and return."""

from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal
from typing import Any, cast

from django.db import IntegrityError, transaction
from rest_framework import serializers
from rest_framework.exceptions import ErrorDetail, ValidationError

from overload.accounts.models import User

from .models import (
    DEFAULT_WEIGHT,
    NAME_MAX_LENGTH,
    Exercise,
    ExerciseMuscle,
    MuscleGroup,
    Role,
    normalize_name,
)

NAME_TAKEN = "name_taken"
NAME_UNIQUE = "exercises_exercise_name_unique"
NO_PRIMARY_MUSCLE = "no_primary_muscle"
MUSCLE_REPEATED = "muscle_repeated"


def may_change(exercise: Exercise, user: User) -> bool:
    """Whether this person may write this exercise (D64).

    Whoever added it, or staff. Staff gains nothing it did not have: the admin
    already edits every row, so this is the same boundary D56 reuses.
    """
    return user.is_staff or exercise.created_by_id == user.pk


def name_taken(name: str, exclude: Exercise | None) -> bool:
    """Whether another exercise already has this name, case regardless."""
    others = Exercise.objects.filter(name__iexact=name)
    if exclude is not None:
        others = others.exclude(pk=exclude.pk)
    return others.exists()


class ExerciseMuscleSerializer(serializers.ModelSerializer[ExerciseMuscle]):
    """A muscle the exercise works. ``weight`` may be left out, and then comes
    from the role (D27) — which is what almost every exercise wants."""

    # The bounds the database holds (D22), repeated so that a value outside them
    # is a per-field code rather than an IntegrityError.
    weight = serializers.DecimalField(
        max_digits=3,
        decimal_places=2,
        min_value=Decimal("0.01"),
        max_value=Decimal("1.00"),
        required=False,
    )

    class Meta:
        model = ExerciseMuscle
        fields = ["muscle_group", "role", "weight"]


class ExerciseSerializer(serializers.ModelSerializer[Exercise]):
    """An exercise with its muscles, as one resource under one ``ETag``.

    The muscles are written inside the exercise and replaced whole, so a client
    sends what it wants the list to be rather than a sequence of edits to it —
    which is what a ``PUT`` means, and what keeps one version covering both.

    Who created the exercise is not sent. A client needs to know whether *its*
    user may change it, and ``editable`` answers exactly that without handing
    every member of the instance a list of who added what.
    """

    # At most one per group, so never more than the twelve: bounded here, before
    # a single item is validated, rather than after a client sent ten thousand.
    # Written as the ListSerializer that many=True builds, because the stubs
    # only know max_length on that class.
    muscles: serializers.ListSerializer[ExerciseMuscle] = serializers.ListSerializer(
        child=ExerciseMuscleSerializer(), max_length=len(MuscleGroup)
    )
    editable = serializers.SerializerMethodField()

    class Meta:
        model = Exercise
        fields = ["id", "name", "load_mode", "muscles", "editable"]
        read_only_fields = ["id"]
        extra_kwargs = {
            # Required, because a PUT replaces the row it names (§ The API
            # contract) and a default would quietly turn it into a PATCH.
            "load_mode": {"required": True},
            # The model's unique constraint is checked by validate_name, which
            # says it with the contract's own code; DRF's generated validator
            # would say it a second time with another.
            "name": {"max_length": NAME_MAX_LENGTH, "validators": []},
        }

    def get_editable(self, exercise: Exercise) -> bool:
        return may_change(exercise, cast(User, self.context["request"].user))

    def validate_name(self, value: str) -> str:
        # DRF has already trimmed it and refused an empty one, so what is left
        # to do is the inside of it.
        name = normalize_name(value)
        if name_taken(name, exclude=self.instance):
            raise serializers.ValidationError(
                "An exercise with this name exists.", code=NAME_TAKEN
            )
        return name

    def validate_muscles(self, muscles: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """At least one primary, and each muscle once.

        "At least one primary" crosses rows, so no ``CHECK`` can hold it (D22):
        an exercise without one would count towards no muscle group at all.
        The repetition is also a constraint, and is caught here first so that
        it is a code rather than an IntegrityError.
        """
        counts = Counter(muscle["muscle_group"] for muscle in muscles)
        if any(count > 1 for count in counts.values()):
            raise serializers.ValidationError(
                "A muscle group appears more than once.", code=MUSCLE_REPEATED
            )
        if not any(muscle["role"] == Role.PRIMARY for muscle in muscles):
            raise serializers.ValidationError(
                "At least one muscle group must be primary.", code=NO_PRIMARY_MUSCLE
            )
        return muscles

    def create(self, validated_data: dict[str, Any]) -> Exercise:
        muscles = validated_data.pop("muscles")
        with _name_kept_unique():
            exercise = Exercise.objects.create(
                **validated_data, created_by=self.context["request"].user
            )
            _write_muscles(exercise, muscles)
        return exercise

    def update(self, exercise: Exercise, validated_data: dict[str, Any]) -> Exercise:
        muscles = validated_data.pop("muscles")
        with _name_kept_unique():
            exercise.name = validated_data["name"]
            exercise.load_mode = validated_data["load_mode"]
            # Saved even when only the muscles changed, so that the version —
            # and with it the ETag — moves whenever the representation does.
            exercise.save()
            exercise.muscles.all().delete()
            _write_muscles(exercise, muscles)
        return exercise


def _write_muscles(exercise: Exercise, muscles: list[dict[str, Any]]) -> None:
    ExerciseMuscle.objects.bulk_create(
        ExerciseMuscle(
            exercise=exercise,
            muscle_group=muscle["muscle_group"],
            role=muscle["role"],
            weight=muscle.get("weight", DEFAULT_WEIGHT[Role(muscle["role"])]),
        )
        for muscle in muscles
    )


@contextmanager
def _name_kept_unique() -> Iterator[None]:
    """One transaction for an exercise and its muscles, in which a name taken
    since `validate_name` looked is reported as a taken name.

    Two people can add the same exercise at the same moment, both pass the
    check, and only the database can say which of them was second (D22). That
    one gets the same code the check would have given, not a server error. Any
    other integrity error is a bug, and is left to say so.
    """
    try:
        with transaction.atomic():
            yield
    except IntegrityError as error:
        if _constraint_of(error) == NAME_UNIQUE:
            taken = ErrorDetail("An exercise with this name exists.", NAME_TAKEN)
            raise ValidationError({"name": [taken]}) from error
        raise


def _constraint_of(error: IntegrityError) -> str | None:
    """The name of the constraint PostgreSQL reported, from psycopg's details."""
    diagnostics = getattr(error.__cause__, "diag", None)
    return getattr(diagnostics, "constraint_name", None)
