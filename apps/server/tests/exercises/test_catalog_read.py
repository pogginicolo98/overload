"""GET /api/v1/exercises/ and /api/v1/exercises/{id}/ — reading the catalog.

The catalog is shared, so everybody signed in reads all of it; what this file
also holds is what reading must not reveal, and the order and the pages a list
of names comes in.
"""

from decimal import Decimal
from uuid import uuid7

import pytest
from django.test import Client
from django.urls import reverse

from overload.accounts.models import User
from overload.exercises.models import Exercise, ExerciseMuscle

from .conftest import signed_in_as

pytestmark = pytest.mark.django_db

LIST = reverse("exercises")


def add(name: str, by: User | None = None, *muscles: tuple[str, str]) -> Exercise:
    """An exercise in the catalog, with chest as its primary unless told."""
    exercise = Exercise.objects.create(name=name, load_mode="total", created_by=by)
    for muscle_group, role in muscles or (("chest", "primary"),):
        ExerciseMuscle.objects.create(
            exercise=exercise,
            muscle_group=muscle_group,
            role=role,
            weight=Decimal("1.00") if role == "primary" else Decimal("0.50"),
        )
    return exercise


def names(client: Client, url: str = LIST) -> list[str]:
    """The names on one page of the list, in the order given."""
    return [exercise["name"] for exercise in client.get(url).json()["results"]]


class TestWhoReads:
    def test_nobody_signed_in_is_refused(self, client: Client) -> None:
        """A 401 and not a 403: the client has to tell "sign in" from "not
        yours" (trap 10)."""
        assert client.get(LIST).status_code == 401

    def test_everybody_signed_in_reads_everybody_s_exercises(
        self, author: User, someone_else: User
    ) -> None:
        """The catalog is shared by design: an exercise added by one person is
        there for the next to pick instead of adding it again."""
        add("Bench press", author)

        assert names(signed_in_as(someone_else)) == ["Bench press"]

    def test_who_added_an_exercise_is_not_sent(
        self, author: User, someone_else: User
    ) -> None:
        """A client needs to know whether its user may change an exercise, not
        who added it. A field never sent cannot be leaked by a later mistake."""
        add("Bench press", author)

        exercise = signed_in_as(someone_else).get(LIST).json()["results"][0]

        assert set(exercise) == {"id", "name", "load_mode", "muscles", "editable"}


class TestTheList:
    def test_names_come_in_alphabetical_order_whatever_their_case(
        self, author: User
    ) -> None:
        """The order the database's collation gives. Under a `C` collation every
        capital would sort first and "crunch" would follow "Squat" — which is
        why this is a test and not an assumption."""
        for name in ("Squat", "crunch", "Deadlift", "bench press"):
            add(name, author)

        assert names(signed_in_as(author)) == [
            "bench press",
            "crunch",
            "Deadlift",
            "Squat",
        ]

    def test_an_empty_catalog_is_an_empty_page(self, author: User) -> None:
        """Not an error: it is what the first person on an instance sees."""
        page = signed_in_as(author).get(LIST).json()

        assert page == {"next": None, "previous": None, "results": []}

    def test_each_exercise_carries_its_muscles_primary_first(
        self, author: User
    ) -> None:
        """One order for one version, since the ETag is strong."""
        add("Bench press", author, ("triceps", "secondary"), ("chest", "primary"))

        muscles = signed_in_as(author).get(LIST).json()["results"][0]["muscles"]

        assert muscles == [
            {"muscle_group": "chest", "role": "primary", "weight": "1.00"},
            {"muscle_group": "triceps", "role": "secondary", "weight": "0.50"},
        ]


class TestSearching:
    @pytest.fixture
    def catalog(self, author: User) -> Client:
        """A few exercises, and a client to search them with."""
        for name in ("Bench press", "Incline bench press", "Squat", "Leg press"):
            add(name, author)
        return signed_in_as(author)

    def test_finds_a_part_of_the_name_case_regardless(self, catalog: Client) -> None:
        """What an autocomplete needs: the letters typed so far, anywhere in
        the name, however they were capitalised."""
        assert names(catalog, f"{LIST}?search=BENCH") == [
            "Bench press",
            "Incline bench press",
        ]

    def test_spaces_in_the_search_are_normalised_like_names(
        self, catalog: Client
    ) -> None:
        """A double space typed into a search box still finds a name, which
        never holds one."""
        assert names(catalog, f"{LIST}?search=%20leg%20%20press%20") == ["Leg press"]

    def test_an_empty_search_is_no_filter(self, catalog: Client) -> None:
        """An emptied search box shows the whole catalog again."""
        assert len(names(catalog, f"{LIST}?search=")) == 4

    def test_a_parameter_that_is_not_the_filter_is_ignored(
        self, catalog: Client
    ) -> None:
        """The filters are an allowlist (§ The API contract): a lookup nobody
        designed is never handed to the ORM, so it filters nothing."""
        url = f"{LIST}?name__startswith=Squat&load_mode=per_side"

        assert len(names(catalog, url)) == 4


class TestPages:
    @pytest.fixture
    def catalog(self, author: User) -> Client:
        """One exercise more than a page holds."""
        Exercise.objects.bulk_create(
            Exercise(name=f"Exercise {number:02}", load_mode="total")
            for number in range(51)
        )
        return signed_in_as(author)

    def test_a_page_holds_fifty_and_points_to_the_next(self, catalog: Client) -> None:
        """The size is the server's to decide, so the cost of a request is."""
        page = catalog.get(LIST).json()

        assert len(page["results"]) == 50
        assert page["previous"] is None
        assert page["next"] is not None

    def test_the_next_page_carries_on_where_the_first_stopped(
        self, catalog: Client
    ) -> None:
        """No row twice and none missing, which is the reason for a cursor."""
        first = catalog.get(LIST).json()
        second = catalog.get(first["next"]).json()

        assert [exercise["name"] for exercise in second["results"]] == ["Exercise 50"]
        assert second["next"] is None
        assert names(catalog, second["previous"]) == names(catalog)

    def test_an_exercise_added_during_the_scroll_neither_repeats_nor_hides_one(
        self, catalog: Client
    ) -> None:
        """An offset would shift every later row by one; a position does not."""
        first = catalog.get(LIST).json()
        add("A first exercise", None)

        second = catalog.get(first["next"]).json()

        assert [exercise["name"] for exercise in second["results"]] == ["Exercise 50"]

    def test_a_cursor_that_is_not_one_is_refused(self, catalog: Client) -> None:
        """A 404 from DRF, in the one error shape, rather than a server error."""
        response = catalog.get(f"{LIST}?cursor=not-a-cursor")

        assert response.status_code == 404
        assert response.json()["code"] == "not_found"


class TestOneExercise:
    def test_carries_its_muscles_and_a_tag(self, author: User) -> None:
        """The tag a client keeps to ask again cheaply and to write with."""
        bench = add("Bench press", author)

        response = signed_in_as(author).get(reverse("exercise", args=[bench.pk]))

        assert response.status_code == 200
        assert response.headers["ETag"] == '"1"'
        assert response.json()["muscles"][0]["muscle_group"] == "chest"

    def test_an_unchanged_one_is_not_sent_again(self, author: User) -> None:
        """304 and no body, for the tag a client already holds (D24)."""
        bench = add("Bench press", author)
        url = reverse("exercise", args=[bench.pk])
        client = signed_in_as(author)
        tag = client.get(url).headers["ETag"]

        response = client.get(url, headers={"if-none-match": tag})

        assert response.status_code == 304
        assert response.content == b""

    def test_one_that_does_not_exist_is_a_404(self, author: User) -> None:
        """In the one error shape, like every other refusal."""
        response = signed_in_as(author).get(reverse("exercise", args=[uuid7()]))

        assert response.status_code == 404
        assert response.json()["code"] == "not_found"

    def test_nobody_signed_in_is_refused(self, client: Client, author: User) -> None:
        """Shared with everybody on the instance, not with the internet."""
        bench = add("Bench press", author)

        assert client.get(reverse("exercise", args=[bench.pk])).status_code == 401


class TestEditable:
    """What a client reads to decide whether to show an edit form (D64)."""

    @pytest.fixture
    def bench(self, author: User) -> Exercise:
        """An exercise added by the author."""
        return add("Bench press", author)

    def editable(self, user: User, exercise: Exercise) -> bool:
        """The flag, as `user` reads it."""
        url = reverse("exercise", args=[exercise.pk])
        return bool(signed_in_as(user).get(url).json()["editable"])

    def test_for_whoever_added_it(self, author: User, bench: Exercise) -> None:
        """Their exercise, so their call."""
        assert self.editable(author, bench) is True

    def test_not_for_somebody_else(self, someone_else: User, bench: Exercise) -> None:
        """Its load mode and muscles decide the numbers in the author's history,
        so another person reads it and does not change it."""
        assert self.editable(someone_else, bench) is False

    def test_for_staff(self, staff: User, bench: Exercise) -> None:
        """Staff already edit every row from the admin; the API grants nothing
        more (D56)."""
        assert self.editable(staff, bench) is True

    def test_not_for_an_ordinary_account_once_the_author_is_gone(
        self, author: User, someone_else: User, bench: Exercise
    ) -> None:
        """With nobody left to own it, only staff can change it."""
        author.delete()

        assert self.editable(someone_else, Exercise.objects.get()) is False
