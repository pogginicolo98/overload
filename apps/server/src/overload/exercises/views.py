"""The catalog: the list everybody on the instance shares, and one exercise.

**Adding an exercise is a `POST` to the collection** (D65). § The API contract
asks for a `PUT` to the address of a resource, so that a write replayed from
D21's queue cannot duplicate a row; the catalog is edited online only, with no
queue behind it, and its unique name would refuse a retried request anyway.
Changing one is a `PUT`, with the preconditions of D24.
"""

from typing import cast

from django.db.models import QuerySet
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import generics, status
from rest_framework.permissions import SAFE_METHODS, BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from overload.accounts.models import User
from overload.common.conditional import ConditionalMixin, etag_for
from overload.common.pagination import CursorPagination

from .models import Exercise, normalize_name
from .serializers import ExerciseSerializer, may_change


class MayChangeExercise(BasePermission):
    """Reading is for anybody signed in; writing, for whoever added the exercise
    or staff (D64). Its load mode and its muscles decide the numbers in the
    history of everybody who uses it, so it is not anybody's to change."""

    def has_object_permission(
        self, request: Request, view: APIView, obj: Exercise
    ) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return may_change(obj, cast(User, request.user))


class ExerciseCursorPagination(CursorPagination):
    """By name, which is unique whatever its case.

    The order is the database's collation, `en_US.utf8` in every PostgreSQL
    this runs on, which puts "crunch" before "Deadlift". A `C` collation would
    put every capital first; a test holds the order, so a database that changed
    it would be noticed.
    """

    ordering = "name"


class ExercisesView(generics.ListCreateAPIView[Exercise]):
    """The shared catalog, and the way to add to it."""

    serializer_class = ExerciseSerializer
    pagination_class = ExerciseCursorPagination

    def get_queryset(self) -> QuerySet[Exercise]:
        exercises = Exercise.objects.prefetch_related("muscles")
        # The one filter, read by name rather than handed to the ORM: a lookup
        # nobody designed is a way to read what a permission failed to protect
        # (§ The API contract). Normalised the way names are, so that a double
        # space typed into a search box still finds the name.
        search = normalize_name(self.request.query_params.get("search", ""))
        if search:
            exercises = exercises.filter(name__icontains=search)
        return exercises

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "search",
                str,
                description="Only exercises whose name contains this, case regardless.",
            )
        ],
        responses={
            200: ExerciseSerializer(many=True),
            401: OpenApiResponse(description="Nobody is signed in."),
        },
        summary="The exercise catalog, by name",
    )
    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        """A page of the catalog, with the cursor to the next one."""
        return super().get(request, *args, **kwargs)

    @extend_schema(
        request=ExerciseSerializer,
        responses={
            201: ExerciseSerializer,
            400: OpenApiResponse(description="The body was not accepted."),
            401: OpenApiResponse(description="Nobody is signed in."),
        },
        summary="Add an exercise to the catalog",
    )
    def post(self, request: Request, *args: object, **kwargs: object) -> Response:
        """Add an exercise, and answer with it and the tag to change it with."""
        return super().post(request, *args, **kwargs)

    def create(self, request: Request, *args: object, **kwargs: object) -> Response:
        """DRF's create, with the `ETag` a client needs to write it next."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        exercise = serializer.save()
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
            headers={"ETag": etag_for(exercise)},
        )


class ExerciseView(ConditionalMixin, generics.RetrieveUpdateAPIView[Exercise]):
    """One exercise, and the way to change it.

    The permission is checked by `get_object`, which the mixin of D24 calls
    before it looks at a precondition — so somebody who may not change an
    exercise is told so, rather than told whether their tag was current.
    """

    permission_classes = (IsAuthenticated, MayChangeExercise)
    serializer_class = ExerciseSerializer
    queryset = Exercise.objects.prefetch_related("muscles")
    # PUT only, as on /me/: a PATCH would invite the belief that a field left
    # out is exempt from the version the request claims. No DELETE either: in a
    # shared catalog that is the operation that breaks other people's
    # references, and staff do it from the admin until it is designed (D64).
    # RUF012 is suppressed for the reason trap 15 gives.
    http_method_names = ["get", "put", "head", "options"]  # noqa: RUF012

    @extend_schema(
        responses={
            200: ExerciseSerializer,
            304: OpenApiResponse(description="Unchanged since the tag presented."),
            401: OpenApiResponse(description="Nobody is signed in."),
            404: OpenApiResponse(description="No such exercise."),
        },
        summary="One exercise of the catalog",
    )
    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        """The exercise with its muscles, and its tag."""
        return super().get(request, *args, **kwargs)

    @extend_schema(
        request=ExerciseSerializer,
        responses={
            200: ExerciseSerializer,
            400: OpenApiResponse(description="The body was not accepted."),
            401: OpenApiResponse(description="Nobody is signed in."),
            403: OpenApiResponse(description="Not this person's to change."),
            404: OpenApiResponse(description="No such exercise."),
            412: OpenApiResponse(description="It changed since it was read."),
            428: OpenApiResponse(description="An If-Match header is required."),
        },
        summary="Replace an exercise, if it has not moved since it was read",
    )
    def put(self, request: Request, *args: object, **kwargs: object) -> Response:
        """Write the name, the load mode and the whole list of muscles."""
        return super().put(request, *args, **kwargs)
