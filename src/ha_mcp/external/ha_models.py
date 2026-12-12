"""Home Assistant API payloads used by the HTTP client."""

from pydantic import AwareDatetime, BaseModel, ConfigDict, JsonValue


class HAEntityState(BaseModel):
    model_config = ConfigDict(extra="allow")
    entity_id: str
    state: str
    attributes: dict[str, JsonValue]
    last_changed: AwareDatetime
    last_updated: AwareDatetime
    last_reported: AwareDatetime | None = None
