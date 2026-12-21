"""The correction applied to the generated schema (overload/common/schema.py).

The committed schema is compared by CI (D26), which proves the hook ran; what
is here is what it is allowed to touch.
"""

from typing import Any

from overload.common.schema import require_every_response_field


def schema(**components: dict[str, Any]) -> dict[str, Any]:
    """A schema holding only these components."""
    return {"components": {"schemas": components}}


def test_a_response_field_optional_in_the_serializer_becomes_required() -> None:
    """DRF writes every declared field into a response, so a client must not
    be told one may be missing."""
    result = require_every_response_field(
        schema(
            ExerciseMuscle={
                "properties": {"role": {}, "weight": {}},
                "required": ["role"],
            }
        ),
        generator=None,
        request=None,
        public=True,
    )

    assert result["components"]["schemas"]["ExerciseMuscle"]["required"] == [
        "role",
        "weight",
    ]


def test_a_request_component_keeps_its_optional_fields() -> None:
    """In a write, leaving ``weight`` out is meaningful: it comes from the role."""
    request = {"properties": {"role": {}, "weight": {}}, "required": ["role"]}

    result = require_every_response_field(
        schema(ExerciseMuscleRequest=dict(request)),
        generator=None,
        request=None,
        public=True,
    )

    assert result["components"]["schemas"]["ExerciseMuscleRequest"] == request


def test_a_component_without_properties_is_left_alone() -> None:
    """An enum has values, not fields."""
    enum = {"enum": ["primary", "secondary"], "type": "string"}

    result = require_every_response_field(
        schema(RoleEnum=dict(enum)), generator=None, request=None, public=True
    )

    assert result["components"]["schemas"]["RoleEnum"] == enum
