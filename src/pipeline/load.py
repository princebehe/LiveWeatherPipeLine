from __future__ import annotations

from pathlib import Path

import duckdb
import polars as pl

DEFAULT_DB_PATH = Path("data/processed/weather.duckdb")
DEFAULT_PARQUET_PATH = Path("data/processed/weather_observations.parquet")


def save_observations(
    df: pl.DataFrame,
    db_path: Path = DEFAULT_DB_PATH,
    parquet_path: Path = DEFAULT_PARQUET_PATH,
) -> int:
    """Upsert transformed observations into DuckDB and export a Parquet snapshot.

    Deduplicates on (city, observation_time) so repeated runs are idempotent.
    Returns total row count stored in DuckDB after the upsert.
    """
    if df.is_empty():
        return 0

    db_path.parent.mkdir(parents=True, exist_ok=True)
    parquet_path.parent.mkdir(parents=True, exist_ok=True)

    with duckdb.connect(str(db_path)) as conn:
        conn.register("incoming_df", df.to_arrow())
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS observations AS
            SELECT * FROM incoming_df WHERE 1 = 0
            """
        )
        conn.execute(
            """
            DELETE FROM observations
            USING incoming_df
            WHERE observations.city = incoming_df.city
              AND observations.observation_time = incoming_df.observation_time
            """
        )
        conn.execute("INSERT INTO observations SELECT * FROM incoming_df")
        conn.execute(
            f"COPY (SELECT * FROM observations ORDER BY observation_time, city) "
            f"TO '{parquet_path.as_posix()}' (FORMAT PARQUET)"
        )
        total_rows = conn.execute("SELECT COUNT(*) FROM observations").fetchone()[0]

    return int(total_rows)
