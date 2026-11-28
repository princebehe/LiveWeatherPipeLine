from __future__ import annotations

import sys
from pathlib import Path

import altair as alt
import duckdb
import httpx
import polars as pl
import streamlit as st

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pipeline.run import run_pipeline

PARQUET_PATH = Path("data/processed/weather_observations.parquet")

st.set_page_config(
    page_title="Live global weather pipeline",
    page_icon=":material/partly_cloudy_day:",
    layout="wide",
)


@st.cache_data(ttl=300)
def load_weather_data(parquet_path: str) -> pl.DataFrame:
    """Load deduplicated weather observations from Parquet via DuckDB."""
    path = Path(parquet_path)
    if not path.exists():
        return pl.DataFrame()
    with duckdb.connect() as conn:
        arrow_table = conn.sql(
            f"""
            SELECT *
            FROM read_parquet('{path.as_posix()}')
            ORDER BY observation_time DESC, city ASC
            """
        ).to_arrow_table()
    return pl.from_arrow(arrow_table)


# Header
st.title(":material/partly_cloudy_day: Self-updating live weather pipeline")
st.caption(
    "Automated ETL pipeline powered by Open-Meteo, Pydantic, Polars, DuckDB, and GitHub Actions."
)

# Sidebar controls
with st.sidebar:
    st.header(":material/tune: Controls")
    if st.button(
        "Fetch live snapshot",
        icon=":material/refresh:",
        type="primary",
        width="stretch",
    ):
        try:
            with st.spinner("Fetching live weather from Open-Meteo..."):
                run_pipeline()
            load_weather_data.clear()
            st.rerun()
        except (httpx.HTTPError, OSError, ValueError) as exc:
            st.error(f"Could not fetch live weather data: {exc}", title="Fetch failed")

    st.divider()
    st.markdown(
        "**Stack**\n"
        "- Extract: `httpx` + `truststore`\n"
        "- Validate: `Pydantic v2`\n"
        "- Transform: `Polars`\n"
        "- Store: `DuckDB` + `Parquet`\n"
        "- Schedule: GitHub Actions (6h)"
    )

# Auto-bootstrap on first launch (useful for fresh Streamlit Community Cloud deploys)
if not PARQUET_PATH.exists():
    try:
        with st.spinner("Bootstrapping initial live weather snapshot..."):
            run_pipeline()
        load_weather_data.clear()
    except (httpx.HTTPError, OSError, ValueError) as exc:
        st.warning(
            f"Initial live fetch failed ({exc}). Click **Fetch live snapshot** in the sidebar to retry.",
            title="Offline or API unavailable",
        )

df = load_weather_data(str(PARQUET_PATH))

if df.is_empty():
    st.warning(
        "No weather observations are available yet. Click **Fetch live snapshot** in the sidebar.",
        title="Dataset empty",
    )
    st.stop()

# City filter (2-5 options -> st.pills)
all_cities = sorted(df["city"].unique().to_list())
selected_cities = st.pills(
    "Cities",
    options=all_cities,
    default=all_cities,
    selection_mode="multi",
    key="city_filter",
)

if not selected_cities:
    st.info("Select at least one city above to display metrics and charts.", title="No cities selected")
    st.stop()

filtered = df.filter(pl.col("city").is_in(selected_cities))
latest_time = filtered["observation_time"].max()
latest_snapshot = filtered.filter(pl.col("observation_time") == latest_time)

avg_temp = latest_snapshot["temperature_c"].mean()
avg_humidity = latest_snapshot["humidity_pct"].mean()
max_wind = latest_snapshot["wind_speed_kmh"].max()

temp_trend = (
    filtered.group_by("observation_time")
    .agg(pl.col("temperature_c").mean())
    .sort("observation_time")["temperature_c"]
    .to_list()
)

# KPI Row
with st.grid(4, gap="medium"):
    st.metric(
        "Tracked cities",
        len(selected_cities),
        border=True,
        height="stretch",
    )
    st.metric(
        "Total observations",
        f"{filtered.height:,}",
        border=True,
        height="stretch",
    )
    st.metric(
        "Avg latest temp",
        f"{avg_temp:.1f} °C" if avg_temp is not None else "N/A",
        border=True,
        height="stretch",
        chart_data=temp_trend if len(temp_trend) > 1 else None,
        chart_type="line",
    )
    st.metric(
        "Peak wind (latest)",
        f"{max_wind:.1f} km/h" if max_wind is not None else "N/A",
        border=True,
        height="stretch",
    )

# Navigation views
view = st.segmented_control(
    "View",
    options=["Overview & trends", "Global map", "Pipeline architecture"],
    default="Overview & trends",
    label_visibility="collapsed",
    key="active_view",
)

if view == "Overview & trends":
    pdf = filtered.to_pandas()
    latest_pdf = latest_snapshot.to_pandas()

    col_left, col_right = st.columns(2)
    with col_left, st.container(border=True):
        st.subheader("Temperature over time")
        temp_chart = (
            alt.Chart(pdf)
            .mark_line(point=True)
            .encode(
                x=alt.X("observation_time:T", title="Observation time (UTC)"),
                y=alt.Y("temperature_c:Q", title="Temperature (°C)"),
                color=alt.Color("city:N", title="City"),
                tooltip=[
                    alt.Tooltip("city:N", title="City"),
                    alt.Tooltip("observation_time:T", title="Time (UTC)"),
                    alt.Tooltip("temperature_c:Q", title="Temp (°C)", format=".1f"),
                    alt.Tooltip("feels_like_delta_c:Q", title="Feels-like Δ (°C)", format="+.1f"),
                ],
            )
        )
        st.altair_chart(temp_chart, alt="Temperature over time by city")

    with col_right, st.container(border=True):
        st.subheader("Latest wind speed & humidity")
        wind_chart = (
            alt.Chart(latest_pdf)
            .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X("city:N", title="City", sort="-y"),
                y=alt.Y("wind_speed_kmh:Q", title="Wind speed (km/h)"),
                color=alt.Color("wind_category:N", title="Category"),
                tooltip=[
                    alt.Tooltip("city:N", title="City"),
                    alt.Tooltip("wind_speed_kmh:Q", title="Wind (km/h)", format=".1f"),
                    alt.Tooltip("wind_category:N", title="Category"),
                    alt.Tooltip("humidity_pct:Q", title="Humidity (%)", format=".0f"),
                ],
            )
        )
        st.altair_chart(wind_chart, alt="Latest wind speed by city")

    with st.container(border=True):
        st.subheader(f"Latest snapshot (UTC {str(latest_time)[:16]})")
        st.dataframe(
            latest_pdf,
            hide_index=True,
            alt="Latest weather observations across selected cities",
            column_config={
                "city": st.column_config.TextColumn("City"),
                "temperature_c": st.column_config.NumberColumn("Temp (°C)", format="%.1f"),
                "apparent_temperature_c": st.column_config.NumberColumn(
                    "Feels like (°C)", format="%.1f"
                ),
                "feels_like_delta_c": st.column_config.NumberColumn(
                    "Feels-like Δ", format="%+.1f"
                ),
                "humidity_pct": st.column_config.ProgressColumn(
                    "Humidity", min_value=0, max_value=100, format="%.0f%%"
                ),
                "wind_speed_kmh": st.column_config.NumberColumn("Wind (km/h)", format="%.1f"),
                "wind_category": st.column_config.TextColumn("Wind class"),
                "precipitation_mm": st.column_config.NumberColumn("Precip (mm)", format="%.1f"),
                "surface_pressure_hpa": st.column_config.NumberColumn(
                    "Pressure (hPa)", format="%.0f"
                ),
                "observation_time": st.column_config.DatetimeColumn(
                    "Observed (UTC)", format="YYYY-MM-DD HH:mm"
                ),
                "latitude": None,
                "longitude": None,
                "ingested_at": None,
                "observation_date": None,
            },
        )

elif view == "Global map":
    with st.container(border=True):
        st.subheader("Monitored stations")
        st.map(
            latest_snapshot.to_pandas(),
            latitude="latitude",
            longitude="longitude",
            alt="Map of monitored weather cities",
        )

elif view == "Pipeline architecture":
    with st.container(border=True):
        st.subheader("End-to-end architecture")
        st.markdown(
            """
            1. **Extract (`src/pipeline/extract.py`)**: Pulls live weather snapshots from the Open-Meteo REST API using `httpx` with retries and `truststore` OS-native TLS verification.
            2. **Validate (`src/pipeline/validate.py`)**: Enforces strict field types and physical bounds via `Pydantic v2`, quarantining malformed records.
            3. **Transform (`src/pipeline/transform.py`)**: Uses `Polars` to cast UTC timestamps and derive `feels_like_delta_c` and `wind_category`.
            4. **Load (`src/pipeline/load.py`)**: Upserts into `DuckDB` (deduplicating on `city` + `observation_time`) and exports a sorted `Parquet` snapshot.
            5. **Automate (`.github/workflows/etl.yml`)**: Runs every 6 hours via GitHub Actions and commits refreshed data.
            """
        )
        st.caption(
            f"Average humidity across latest snapshot: {avg_humidity:.0f}% | "
            f"Parquet store: `{PARQUET_PATH.as_posix()}`"
        )
