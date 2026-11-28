from __future__ import annotations

from pathlib import Path

import polars as pl

from pipeline.load import save_observations
from pipeline.transform import transform_observations
from pipeline.validate import validate_records

SAMPLE_VALID = {
    "city": "Copenhagen",
    "latitude": 55.6761,
    "longitude": 12.5683,
    "observation_time": "2026-11-27T18:00",
    "temperature_c": 6.4,
    "apparent_temperature_c": 3.1,
    "humidity_pct": 82.0,
    "precipitation_mm": 0.0,
    "wind_speed_kmh": 18.5,
    "surface_pressure_hpa": 1013.2,
    "ingested_at": "2026-11-27T18:05:00+00:00",
}


def test_validate_records_accepts_valid_and_rejects_invalid() -> None:
    invalid = {**SAMPLE_VALID, "humidity_pct": 140.0}
    valid, rejected = validate_records([SAMPLE_VALID, invalid])

    assert len(valid) == 1
    assert len(rejected) == 1
    assert valid[0]["city"] == "Copenhagen"


def test_transform_observations_adds_derived_columns() -> None:
    valid, _ = validate_records([SAMPLE_VALID])
    df = transform_observations(valid)

    assert df.height == 1
    assert df["wind_category"][0] == "Breezy"
    assert df["feels_like_delta_c"][0] == -3.3


def test_save_observations_is_idempotent(tmp_path: Path) -> None:
    valid, _ = validate_records([SAMPLE_VALID])
    df = transform_observations(valid)

    db_path = tmp_path / "test.duckdb"
    parquet_path = tmp_path / "test.parquet"

    first_count = save_observations(df, db_path=db_path, parquet_path=parquet_path)
    second_count = save_observations(df, db_path=db_path, parquet_path=parquet_path)

    assert first_count == 1
    assert second_count == 1
    assert parquet_path.exists()
    assert pl.read_parquet(parquet_path).height == 1
