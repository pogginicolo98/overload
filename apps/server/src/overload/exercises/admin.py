"""The catalog in the Django admin, which is where staff delete an exercise.

There is no `DELETE` in the API (D64): in a shared catalog removing an exercise
is the operation that can break somebody else's references, and until those
references exist and the rule for them is designed, it is done here, by staff.
"""

from typing import Any

from django.contrib import admin
from django.core.exceptions import ValidationError
from django.forms.models import BaseInlineFormSet

from .models import Exercise, ExerciseMuscle, Role
from .serializers import NO_PRIMARY_MUSCLE


class MusclesFormSet(BaseInlineFormSet):  # type: ignore[type-arg]
    """The rule the serializer holds, held here too: the admin is a write path,
    and no ``CHECK`` can see across the rows of an exercise (D22)."""

    def clean(self) -> None:
        super().clean()
        kept = [
            form.cleaned_data
            for form in self.forms
            if form.cleaned_data and not form.cleaned_data.get("DELETE")
        ]
        if not any(muscle.get("role") == Role.PRIMARY for muscle in kept):
            raise ValidationError(
                "At least one muscle group must be primary.", code=NO_PRIMARY_MUSCLE
            )


class ExerciseMuscleInline(admin.TabularInline):  # type: ignore[type-arg]
    model = ExerciseMuscle
    formset = MusclesFormSet
    fields = ("muscle_group", "role", "weight")
    extra = 0


@admin.register(Exercise)
# Unparameterised, for the reason trap 4 of apps/server/AGENTS.md gives.
class ExerciseAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    fields = ("name", "load_mode", "created_by", "created_at", "updated_at", "version")
    readonly_fields = ("created_by", "created_at", "updated_at", "version")
    inlines = (ExerciseMuscleInline,)
    list_display = ("name", "load_mode", "created_by")
    list_filter = ("load_mode",)
    search_fields = ("name",)
    ordering = ("name",)

    def save_model(self, request: Any, obj: Exercise, form: Any, change: bool) -> None:
        """Record staff as the author of an exercise added from here."""
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
