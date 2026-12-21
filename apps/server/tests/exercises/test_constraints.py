"""The catalog's constraints of D22, each shown refusing what it names.

Every write here goes through the plain manager, which runs no validation,
because that is the point: a constraint protects the data against an import
script, a shell at night and a bug in the serializer, and a constraint with no
test is a claim.
"""

from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction

from overload.accounts.models import User
from overload.exercises.models import Exercise, ExerciseMuscle

pytestmark = pytest.mark.django_db


def exercise(name: str = "Bench press", load_mode: str = "total") -> Exercise:
    """Store an exercise without validation."""
    with transaction.atomic():
        return Exercise.objects.create(name=name, load_mode=load_mode)


def muscle(
    on: Exercise,
    muscle_group: str = "chest",
    role: str = "primary",
    weight: Decimal = Decimal("1.00"),
) -> ExerciseMuscle:
    """Store a muscle link without validation."""
    with transaction.atomic():
        return ExerciseMuscle.objects.create(
            exercise=on, muscle_group=muscle_group, role=role, weight=weight
        )


class TestTheName:
    def test_the_same_name_in_another_case_is_refused(self) -> None:
        """One exercise per name, however it is capitalised: two would split
        one movement's history across two charts."""
        exercise("Bench press")

        with pytest.raises(IntegrityError, match="exercises_exercise_name_unique"):
            exercise("BENCH PRESS")

    def test_the_case_typed_is_kept(self) -> None:
        """Uniqueness ignores case; storage does not. "RDL" is how people write
        it, and lowering it would be a loss for nothing."""
        assert exercise("RDL").name == "RDL"

    @pytest.mark.parametrize(
        "name",
        ["", " Bench press", "Bench press ", "Bench  press", "Bench\tpress"],
    )
    def test_a_name_that_is_not_normalised_is_refused(self, name: str) -> None:
        """Empty, padded, or spaced twice. Each would be a second exercise that
        nobody can tell apart from the first in a list of names."""
        with pytest.raises(IntegrityError, match="exercises_exercise_name_normalized"):
            exercise(name)

    def test_a_normalised_name_of_several_words_is_accepted(self) -> None:
        """Single spaces between words are what a normalised name looks like."""
        assert exercise("Lat machine, wide grip").pk is not None


def test_an_unknown_load_mode_is_refused() -> None:
    """A set of choices is constrained in the database too (D22): the load
    mode is what turns a logged number into a load, and an unknown one would
    make every set of the exercise uncountable."""
    with pytest.raises(IntegrityError, match="exercises_exercise_load_mode_known"):
        exercise(load_mode="per_arm")


class TestTheMuscles:
    def test_an_unknown_muscle_group_is_refused(self) -> None:
        """The twelve are a closed list; anything else counts towards nothing."""
        with pytest.raises(
            IntegrityError, match="exercises_exercisemuscle_muscle_group_known"
        ):
            muscle(exercise(), muscle_group="lats")

    def test_an_unknown_role_is_refused(self) -> None:
        """Primary or secondary, which is what the default weight follows."""
        with pytest.raises(IntegrityError, match="exercises_exercisemuscle_role_known"):
            muscle(exercise(), role="tertiary")

    def test_a_muscle_twice_on_one_exercise_is_refused(self) -> None:
        """Twice would credit the muscle twice for every set."""
        bench = exercise()
        muscle(bench, muscle_group="triceps", role="secondary")

        with pytest.raises(
            IntegrityError, match="exercises_exercisemuscle_once_per_exercise"
        ):
            muscle(bench, muscle_group="triceps", role="primary")

    def test_the_same_muscle_on_two_exercises_is_accepted(self) -> None:
        """The uniqueness is per exercise, not across the catalog."""
        muscle(exercise("Bench press"))

        assert muscle(exercise("Chest press")).pk is not None

    @pytest.mark.parametrize(
        "weight", [Decimal("0"), Decimal("-0.50"), Decimal("1.01")]
    )
    def test_a_weight_outside_the_bounds_is_refused(self, weight: Decimal) -> None:
        """Zero is not working the muscle; above one is a set counting for more
        than itself, which is the chart D27 calls confidently wrong."""
        with pytest.raises(
            IntegrityError, match="exercises_exercisemuscle_weight_bounded"
        ):
            muscle(exercise(), weight=weight)

    @pytest.mark.parametrize("weight", [Decimal("0.01"), Decimal("1.00")])
    def test_a_weight_at_a_bound_is_accepted(self, weight: Decimal) -> None:
        """Both ends are legitimate: a bound one step too tight rejects data
        rather than protecting it."""
        assert muscle(exercise(), weight=weight).weight == weight


def test_an_exercise_outlives_the_account_that_added_it(author: User) -> None:
    """The catalog is shared, so deleting an account must not delete what
    everybody else has been logging against."""
    bench = Exercise.objects.create(
        name="Bench press", load_mode="total", created_by=author
    )

    author.delete()

    bench.refresh_from_db()
    assert bench.created_by is None
