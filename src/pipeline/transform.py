from __future__ import annotations

from typing import Any

import polars as pl


def transform_observations(valid_records: list[dict[str, Any]]) -> pl.DataFrame:
    """Clean validated weather records and compute derived analytical features."""
    if not valid_records:
        return pl.DataFrame()

    df = pl.DataFrame(valid_records)

    return (
        df.with_columns(
            pl.col("observation_time").cast(pl.Datetime("us", "UTC")),
            pl.col("ingested_at").cast(pl.Datetime("us", "UTC")),
            (pl.col("apparent_temperature_c") - pl.col("temperature_c"))
            .round(2)
            .alias("feels_like_delta_c"),
            pl.when(pl.col("wind_speed_kmh") < 12.0)
            .then(pl.lit("Calm"))
            .when(pl.col("wind_speed_kmh") < 30.0)
            .then(pl.lit("Breezy"))
            .otherwise(pl.lit("Windy"))
            .alias("wind_category"),
            pl.col("observation_time").dt.date().alias("observation_date"),
        )
        .unique(subset=["city", "observation_time"], keep="last")
        .sort(["observation_time", "city"])
    )
