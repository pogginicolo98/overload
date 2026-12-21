"""The catalog in the admin: where staff look at it, and the one place an
exercise can be deleted (D64)."""

from typing import Any

import pytest
from django.test import Client

from overload.accounts.models import User
from overload.exercises.models import Exercise, ExerciseMuscle

pytestmark = pytest.mark.django_db

PASSWORD = "an-ordinary-passphrase-42"


@pytest.fixture
def superuser() -> User:
    """An account allowed to change anything in the admin."""
    return User.objects.create_superuser("root", PASSWORD)


@pytest.fixture
def signed_in(client: Client, superuser: User) -> Client:
    """A test client signed in as a superuser."""
    client.force_login(superuser)
    return client


def form(name: str, *muscles: tuple[str, str, str]) -> dict[str, Any]:
    """The add form as the browser posts it, inline management form included."""
    data: dict[str, Any] = {
        "name": name,
        "load_mode": "total",
        "muscles-TOTAL_FORMS": str(len(muscles)),
        "muscles-INITIAL_FORMS": "0",
        "muscles-MIN_NUM_FORMS": "0",
        "muscles-MAX_NUM_FORMS": "1000",
        "_save": "Save",
    }
    for index, (muscle_group, role, weight) in enumerate(muscles):
        data[f"muscles-{index}-muscle_group"] = muscle_group
        data[f"muscles-{index}-role"] = role
        data[f"muscles-{index}-weight"] = weight
    return data


def test_the_list_opens(signed_in: Client) -> None:
    """With an exercise on it, which is what staff come to look at."""
    Exercise.objects.create(name="Bench press", load_mode="total")

    response = signed_in.get("/admin/exercises/exercise/")

    assert response.status_code == 200
    assert b"Bench press" in response.content


def test_an_exercise_opens_with_its_muscles(signed_in: Client) -> None:
    """Renders every field and the inline, where a mistyped name shows up."""
    bench = Exercise.objects.create(name="Bench press", load_mode="total")
    ExerciseMuscle.objects.create(
        exercise=bench, muscle_group="chest", role="primary", weight="1.00"
    )

    response = signed_in.get(f"/admin/exercises/exercise/{bench.pk}/change/")

    assert response.status_code == 200
    assert b"muscles-0-muscle_group" in response.content


def test_adding_one_records_staff_as_its_author(
    signed_in: Client, superuser: User
) -> None:
    """And normalises the name the way the API does, instead of handing the
    constraint a padded one and showing a server error."""
    response = signed_in.post(
        "/admin/exercises/exercise/add/",
        form("  Bench   press ", ("chest", "primary", "1.00")),
    )

    assert response.status_code == 302
    bench = Exercise.objects.get()
    assert (bench.name, bench.created_by) == ("Bench press", superuser)
    assert bench.muscles.count() == 1


def test_adding_one_without_a_primary_muscle_is_refused(signed_in: Client) -> None:
    """The rule the serializer holds, held on this path too: no CHECK can see
    across an exercise's rows (D22)."""
    response = signed_in.post(
        "/admin/exercises/exercise/add/",
        form("Bench press", ("triceps", "secondary", "0.50")),
    )

    assert response.status_code == 200
    assert b"At least one muscle group must be primary." in response.content
    assert not Exercise.objects.exists()


def test_a_name_taken_in_another_case_is_a_form_error(signed_in: Client) -> None:
    """Django validates the expression constraint before saving, so staff see
    the field refused rather than a server error."""
    Exercise.objects.create(name="Bench press", load_mode="total")

    response = signed_in.post(
        "/admin/exercises/exercise/add/",
        form("BENCH PRESS", ("chest", "primary", "1.00")),
    )

    assert response.status_code == 200
    assert Exercise.objects.count() == 1


def test_staff_can_delete_one(signed_in: Client) -> None:
    """The API has no DELETE (D64); this is where a duplicate goes away."""
    bench = Exercise.objects.create(name="Bench press", load_mode="total")
    ExerciseMuscle.objects.create(
        exercise=bench, muscle_group="chest", role="primary", weight="1.00"
    )

    response = signed_in.post(
        f"/admin/exercises/exercise/{bench.pk}/delete/", {"post": "yes"}
    )

    assert response.status_code == 302
    assert not Exercise.objects.exists()
    assert not ExerciseMuscle.objects.exists()
