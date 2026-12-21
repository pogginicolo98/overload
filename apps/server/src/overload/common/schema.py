"""Corrections to the generated schema, so that it says what the API does.

D26 makes the schema the contract every client generates its types from (D30),
which means a field it calls optional is a field every client has to handle
being absent — whether or not the server ever leaves it out.
"""

from typing import Any


def require_every_response_field(
    result: dict[str, Any], generator: object, request: object, public: bool
) -> dict[str, Any]:
    """Mark every property of a response component as required.

    drf-spectacular derives "required" from the serializer field, which is a
    statement about the *request*: a muscle's ``weight`` may be left out of a
    write, and then comes from its role. A response is another matter — DRF
    writes every field a serializer declares into every representation, so
    nothing in a response is ever absent. ``COMPONENT_SPLIT_REQUEST`` already
    gives requests components of their own, suffixed ``Request``, so the rest
    are responses and are corrected here. A field that may be empty is
    ``nullable``, which this leaves alone.
    """
    for name, component in result.get("components", {}).get("schemas", {}).items():
        if name.endswith("Request") or "properties" not in component:
            continue
        component["required"] = sorted(component["properties"])
    return result
