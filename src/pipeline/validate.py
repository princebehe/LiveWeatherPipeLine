from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, ValidationError


class WeatherObservation(BaseModel):
    city: str = Field(min_length=1)
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    observation_time: datetime
    temperature_c: float = Field(ge=-90.0, le=65.0)
    apparent_temperature_c: float = Field(ge=-100.0, le=75.0)
    humidity_pct: float = Field(ge=0.0, le=100.0)
    precipitation_mm: float = Field(ge=0.0)
    wind_speed_kmh: float = Field(ge=0.0, le=400.0)
    surface_pressure_hpa: float = Field(ge=800.0, le=1100.0)
    ingested_at: datetime


def validate_records(
    raw_records: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Validate raw API records against the WeatherObservation schema.

    Returns a tuple of (valid_records, rejected_records).
    """
    valid: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for record in raw_records:
        try:
            obs = WeatherObservation.model_validate(record)
            valid.append(obs.model_dump(mode="python"))
        except ValidationError as exc:
            rejected.append({"record": record, "error": str(exc)})

    return valid, rejected
