"""POST /api/v1/exercises/ and PUT /api/v1/exercises/{id}/ — adding to the
catalog and changing it.

Who may write what is the part that matters most (D64): the catalog is shared,
and an exercise's load mode and muscles decide the numbers in the history of
everybody who uses it. The header protocol itself is tested once, in
tests/common/test_conditional.py; what is here is that this view applies it.
"""

from typing import TYPE_CHECKING, Any

import pytest
from django.test import Client
from django.urls import reverse

from overload.accounts.models import User
from overload.exercises import serializers
from overload.exercises.models import Exercise, ExerciseMuscle, MuscleGroup

from .conftest import signed_in_as

if TYPE_CHECKING:
    from django.test.client import _MonkeyPatchedWSGIResponse as Response

pytestmark = pytest.mark.django_db

LIST = reverse("exercises")


def body(**changes: Any) -> dict[str, Any]:
    """A bench press as a client would send it, with some fields changed."""
    exercise: dict[str, Any] = {
        "name": "Bench press",
        "load_mode": "total",
        "muscles": [
            {"muscle_group": "chest", "role": "primary"},
            {"muscle_group": "triceps", "role": "secondary"},
        ],
    }
    exercise.update(changes)
    return exercise


def post(client: Client, exercise: dict[str, Any]) -> Response:
    """Add an exercise."""
    return client.post(LIST, exercise, "application/json")


def put(
    client: Client, url: str, exercise: dict[str, Any], tag: str | None
) -> Response:
    """Replace an exercise, presenting `tag` unless it is None."""
    headers = {} if tag is None else {"if-match": tag}
    return client.put(url, exercise, "application/json", headers=headers)


def field_codes(response: Response) -> dict[str, list[str]]:
    """The per-field codes of a validation failure (§ The API contract)."""
    assert response.status_code == 400, response.json()
    assert response.json()["code"] == "validation_failed"
    codes: dict[str, list[str]] = response.json()["fields"]
    return codes


class TestAdding:
    def test_answers_with_the_exercise_and_its_tag(self, author: User) -> None:
        """201, the representation a GET would give, and the tag to change it
        with — so the client does not have to read it back first."""
        response = post(signed_in_as(author), body())

        assert response.status_code == 201
        assert response.headers["ETag"] == '"1"'
        exercise = response.json()
        assert exercise["name"] == "Bench press"
        assert exercise["editable"] is True

    def test_records_who_added_it(self, author: User) -> None:
        """Which is what decides who may change it later (D64)."""
        post(signed_in_as(author), body())

        assert Exercise.objects.get().created_by == author

    def test_weights_left_out_come_from_the_role(self, author: User) -> None:
        """1.00 for a primary and 0.50 for a secondary (D27): what almost every
        exercise wants, and why a person can ignore weights entirely."""
        muscles = post(signed_in_as(author), body()).json()["muscles"]

        assert muscles == [
            {"muscle_group": "chest", "role": "primary", "weight": "1.00"},
            {"muscle_group": "triceps", "role": "secondary", "weight": "0.50"},
        ]

    def test_a_weight_given_is_kept(self, author: User) -> None:
        """Editable where the convention does not describe the exercise."""
        muscles = [
            {"muscle_group": "chest", "role": "primary"},
            {"muscle_group": "triceps", "role": "secondary", "weight": "0.30"},
        ]

        post(signed_in_as(author), body(muscles=muscles))

        triceps = ExerciseMuscle.objects.get(muscle_group="triceps")
        assert str(triceps.weight) == "0.30"

    def test_the_name_is_stored_normalised(self, author: User) -> None:
        """Padding and double spaces are typing, not part of the name."""
        post(signed_in_as(author), body(name="  Bench   press "))

        assert Exercise.objects.get().name == "Bench press"

    def test_nobody_signed_in_is_refused(self, client: Client) -> None:
        """401, and nothing is written."""
        assert post(client, body()).status_code == 401
        assert not Exercise.objects.exists()

    def test_a_request_without_its_csrf_token_is_refused(self, author: User) -> None:
        """A signed-in browser can be made to send a request by another site;
        the token is what tells the two apart."""
        client = Client(enforce_csrf_checks=True)
        client.force_login(author)

        assert post(client, body()).status_code == 403
        assert not Exercise.objects.exists()


class TestWhatAddingRefuses:
    def test_a_name_taken_in_another_case(self, author: User) -> None:
        """The same exercise twice would split one movement's history across
        two charts. The code is the contract's, for the client to translate."""
        client = signed_in_as(author)
        post(client, body(name="Bench press"))

        assert field_codes(post(client, body(name="BENCH  PRESS"))) == {
            "name": ["name_taken"]
        }

    def test_a_name_taken_between_the_check_and_the_write(
        self, author: User, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Two people adding the same exercise at once both pass the check, and
        only the database knows who was second (D22). The second gets the same
        code, not a server error. Simulated by letting the check miss a name
        that is already stored, which is the state the race leaves."""
        client = signed_in_as(author)
        post(client, body(name="Bench press"))
        monkeypatch.setattr(serializers, "name_taken", lambda name, exclude: False)

        response = post(client, body(name="bench press"))

        assert field_codes(response) == {"name": ["name_taken"]}
        assert Exercise.objects.count() == 1

    @pytest.mark.parametrize("name", ["", "   "])
    def test_an_empty_name(self, author: User, name: str) -> None:
        """Nothing to find it by."""
        assert field_codes(post(signed_in_as(author), body(name=name))) == {
            "name": ["blank"]
        }

    def test_a_name_too_long(self, author: User) -> None:
        """The column's length, said as a code rather than a database error."""
        response = post(signed_in_as(author), body(name="x" * 101))

        assert field_codes(response) == {"name": ["max_length"]}

    def test_an_unknown_load_mode(self, author: User) -> None:
        """Only the five of § Load modes turn a number into a load."""
        response = post(signed_in_as(author), body(load_mode="per_arm"))

        assert field_codes(response) == {"load_mode": ["invalid_choice"]}

    def test_no_muscles(self, author: User) -> None:
        """An exercise that works nothing counts towards no muscle group."""
        response = post(signed_in_as(author), body(muscles=[]))

        assert field_codes(response) == {"muscles": ["no_primary_muscle"]}

    def test_no_primary_muscle(self, author: User) -> None:
        """Every exercise has a muscle it is mostly for. Held by the serializer,
        because no CHECK can see across rows (D22)."""
        muscles = [{"muscle_group": "triceps", "role": "secondary"}]

        response = post(signed_in_as(author), body(muscles=muscles))

        assert field_codes(response) == {"muscles": ["no_primary_muscle"]}

    def test_a_muscle_twice(self, author: User) -> None:
        """Caught before the constraint, so it is a code and not a 500."""
        muscles = [
            {"muscle_group": "chest", "role": "primary"},
            {"muscle_group": "chest", "role": "secondary"},
        ]

        response = post(signed_in_as(author), body(muscles=muscles))

        assert field_codes(response) == {"muscles": ["muscle_repeated"]}

    def test_more_muscles_than_there_are_groups(self, author: User) -> None:
        """Refused as a whole before any item is looked at, so the size of what
        the server validates is bounded by the contract, not by the client."""
        muscles = [{"muscle_group": "chest", "role": "primary"}] * 13

        response = post(signed_in_as(author), body(muscles=muscles))

        assert field_codes(response) == {"muscles": ["max_length"]}

    def test_one_of_each_of_the_twelve_groups(self, author: User) -> None:
        """The bound is the list of groups, and the whole list fits."""
        groups = [choice.value for choice in MuscleGroup]
        muscles = [{"muscle_group": group, "role": "primary"} for group in groups]

        response = post(signed_in_as(author), body(muscles=muscles))

        assert response.status_code == 201
        assert ExerciseMuscle.objects.count() == 12

    @pytest.mark.parametrize(
        ("weight", "code"), [("0.00", "min_value"), ("1.01", "max_value")]
    )
    def test_a_weight_outside_the_bounds(
        self, author: User, weight: str, code: str
    ) -> None:
        """The bounds the database holds, said as a code (D22)."""
        muscles = [{"muscle_group": "chest", "role": "primary", "weight": weight}]

        response = post(signed_in_as(author), body(muscles=muscles))

        assert field_codes(response) == {"muscles": [code]}

    @pytest.mark.parametrize(
        ("muscle", "code"),
        [
            ({"muscle_group": "lats", "role": "primary"}, "invalid_choice"),
            ({"muscle_group": "chest", "role": "main"}, "invalid_choice"),
            ({"role": "primary"}, "required"),
        ],
    )
    def test_a_muscle_that_is_not_one(
        self, author: User, muscle: dict[str, str], code: str
    ) -> None:
        """An unknown group or role, or a muscle with no group at all."""
        response = post(signed_in_as(author), body(muscles=[muscle]))

        assert field_codes(response) == {"muscles": [code]}

    def test_nothing_is_left_behind_by_a_refusal(self, author: User) -> None:
        """An exercise and its muscles are written together or not at all."""
        post(signed_in_as(author), body(muscles=[]))

        assert not Exercise.objects.exists()
        assert not ExerciseMuscle.objects.exists()


@pytest.fixture
def bench(author: User) -> Exercise:
    """A bench press the author added through the API."""
    post(signed_in_as(author), body())
    return Exercise.objects.get()


def url_of(exercise: Exercise) -> str:
    """The address of one exercise."""
    return reverse("exercise", args=[exercise.pk])


class TestChanging:
    def test_whoever_added_it_may(self, author: User, bench: Exercise) -> None:
        """Their exercise, so their correction to make."""
        response = put(
            signed_in_as(author), url_of(bench), body(load_mode="per_side"), '"1"'
        )

        assert response.status_code == 200
        assert response.headers["ETag"] == '"2"'
        bench.refresh_from_db()
        assert bench.load_mode == "per_side"

    def test_staff_may(self, staff: User, bench: Exercise) -> None:
        """Staff already edit every row from the admin (D56, D64)."""
        response = put(
            signed_in_as(staff), url_of(bench), body(name="Flat bench"), '"1"'
        )

        assert response.status_code == 200
        bench.refresh_from_db()
        assert bench.name == "Flat bench"

    def test_somebody_else_may_not(self, someone_else: User, bench: Exercise) -> None:
        """Changing the load mode of an exercise the author logs against would
        rewrite every load in their history. Refused, and nothing changes."""
        response = put(
            signed_in_as(someone_else), url_of(bench), body(load_mode="per_side"), '"1"'
        )

        assert response.status_code == 403
        bench.refresh_from_db()
        assert bench.load_mode == "total"

    def test_somebody_else_is_refused_before_the_precondition_is_read(
        self, someone_else: User, bench: Exercise
    ) -> None:
        """A 403 whatever the tag, rather than a 412 or a 428 that would tell
        somebody with no right to write whether their tag was current."""
        client = signed_in_as(someone_else)

        assert put(client, url_of(bench), body(), None).status_code == 403
        assert put(client, url_of(bench), body(), '"7"').status_code == 403

    def test_the_muscles_are_replaced_whole(
        self, author: User, bench: Exercise
    ) -> None:
        """A PUT sends what the list should be, so a muscle left out is gone."""
        muscles = [{"muscle_group": "shoulders", "role": "primary"}]

        put(signed_in_as(author), url_of(bench), body(muscles=muscles), '"1"')

        assert list(bench.muscles.values_list("muscle_group", flat=True)) == [
            "shoulders"
        ]

    def test_changing_only_the_muscles_moves_the_tag(
        self, author: User, bench: Exercise
    ) -> None:
        """They are part of the representation, so a client holding the old
        tag must be told the exercise changed."""
        muscles = [{"muscle_group": "chest", "role": "primary"}]
        client = signed_in_as(author)

        put(client, url_of(bench), body(muscles=muscles), '"1"')

        assert put(client, url_of(bench), body(), '"1"').status_code == 412

    def test_keeping_its_own_name_in_another_case_is_not_a_clash(
        self, author: User, bench: Exercise
    ) -> None:
        """The uniqueness check leaves out the exercise being changed."""
        response = put(
            signed_in_as(author), url_of(bench), body(name="BENCH PRESS"), '"1"'
        )

        assert response.status_code == 200

    def test_taking_another_exercise_s_name_is_refused(
        self, author: User, bench: Exercise
    ) -> None:
        """Renaming is how two exercises would become one name."""
        client = signed_in_as(author)
        post(
            client,
            body(
                name="Squat",
                muscles=[{"muscle_group": "quadriceps", "role": "primary"}],
            ),
        )

        response = put(client, url_of(bench), body(name="squat"), '"1"')

        assert field_codes(response) == {"name": ["name_taken"]}

    def test_without_a_tag_is_refused(self, author: User, bench: Exercise) -> None:
        """428: the protection is part of the contract, not an option (D24)."""
        response = put(signed_in_as(author), url_of(bench), body(), None)

        assert response.status_code == 428

    def test_with_a_stale_tag_is_refused(self, author: User, bench: Exercise) -> None:
        """412, and the newer value stays."""
        client = signed_in_as(author)
        put(client, url_of(bench), body(name="Flat bench"), '"1"')

        response = put(client, url_of(bench), body(name="Bench"), '"1"')

        assert response.status_code == 412
        bench.refresh_from_db()
        assert bench.name == "Flat bench"

    def test_a_refused_change_leaves_the_muscles_alone(
        self, author: User, bench: Exercise
    ) -> None:
        """The exercise and its muscles change together or not at all."""
        muscles = [{"muscle_group": "triceps", "role": "secondary"}]

        put(signed_in_as(author), url_of(bench), body(muscles=muscles), '"1"')

        assert bench.muscles.count() == 2

    def test_the_author_is_not_changed_by_somebody_else_s_edit(
        self, author: User, staff: User, bench: Exercise
    ) -> None:
        """Staff correcting an exercise does not take it over."""
        put(signed_in_as(staff), url_of(bench), body(name="Flat bench"), '"1"')

        bench.refresh_from_db()
        assert bench.created_by == author

    @pytest.mark.parametrize("method", ["patch", "delete"])
    def test_there_is_no_partial_update_and_no_delete(
        self, author: User, bench: Exercise, method: str
    ) -> None:
        """No PATCH, as on /me/; no DELETE until removing a shared exercise has
        a rule for the references it would break (D64)."""
        response = getattr(signed_in_as(author), method)(url_of(bench))

        assert response.status_code == 405
        assert Exercise.objects.exists()
