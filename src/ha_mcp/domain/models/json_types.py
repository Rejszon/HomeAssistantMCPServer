"""Shared JSON types with portable schemas for MCP responses."""

from typing import Annotated

from pydantic import JsonValue, WithJsonSchema

JsonObject = Annotated[
    dict[str, JsonValue], WithJsonSchema({"type": "object", "additionalProperties": True})
]
JsonOutputValue = (
    str
    | int
    | float
    | bool
    | JsonObject
    | Annotated[list[JsonValue], WithJsonSchema({"type": "array"})]
    | None
)
