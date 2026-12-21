"""Where the catalog lives."""

from django.urls import path

from .views import ExercisesView, ExerciseView

urlpatterns = [
    path("exercises/", ExercisesView.as_view(), name="exercises"),
    path("exercises/<uuid:pk>/", ExerciseView.as_view(), name="exercise"),
]
