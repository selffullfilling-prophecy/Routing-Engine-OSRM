from __future__ import annotations

from pydantic import BaseModel

try:
    from pydantic import field_validator
except ImportError:  # pragma: no cover - compatibility for Pydantic v1
    from pydantic import validator as field_validator


class HexZone(BaseModel):
    hex_id: str
    center_lat: float
    center_lon: float
    city: str
    h3_resolution: int

    @field_validator("hex_id", "city")
    def must_not_be_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Value must not be empty")
        return value

    @field_validator("center_lat")
    def latitude_must_be_valid(cls, value: float) -> float:
        if value < -90 or value > 90:
            raise ValueError("Latitude must be between -90 and 90")
        return value

    @field_validator("center_lon")
    def longitude_must_be_valid(cls, value: float) -> float:
        if value < -180 or value > 180:
            raise ValueError("Longitude must be between -180 and 180")
        return value
