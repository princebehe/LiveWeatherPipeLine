<div align="center">

# LiveWeatherPipeLine

### A self-updating weather ETL pipeline and interactive analytics dashboard.

**Automated ingestion, strict schema validation, columnar storage, and live visualization—zero API keys required.**

[![Live Dashboard](https://img.shields.io/badge/Live_Dashboard-Streamlit_Cloud-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://liveweatherpipeline.streamlit.app/)
[![CI](https://img.shields.io/github/actions/workflow/status/princebehe/LiveWeatherPipeLine/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/princebehe/LiveWeatherPipeLine/actions/workflows/ci.yml)
[![Scheduled ETL](https://img.shields.io/github/actions/workflow/status/princebehe/LiveWeatherPipeLine/etl.yml?branch=main&style=flat-square&label=Scheduled%20ETL)](https://github.com/princebehe/LiveWeatherPipeLine/actions/workflows/etl.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Polars](https://img.shields.io/badge/Polars-DataFrames-CD792C?style=flat-square)](https://pola.rs/)
[![DuckDB](https://img.shields.io/badge/DuckDB-Parquet-FFF000?style=flat-square&logo=duckdb&logoColor=black)](https://duckdb.org/)
[![Ruff](https://img.shields.io/badge/code%20style-ruff-D7FF64?style=flat-square)](https://docs.astral.sh/ruff/)

**[Live App](https://liveweatherpipeline.streamlit.app/) · [GitHub Actions](https://github.com/princebehe/LiveWeatherPipeLine/actions) · [Report an Issue](https://github.com/princebehe/LiveWeatherPipeLine/issues)**

<a href="https://liveweatherpipeline.streamlit.app/"><img alt="Open Live Weather Dashboard" src="https://img.shields.io/badge/Launch%20Live%20Dashboard-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" height="40"></a>

<br /><br />

[In plain English](#how-it-works-in-plain-english) · [Quick start](#quick-start) · [Architecture](#architecture) · [Pipeline stages](#pipeline-stages) · [Data schema](#data-schema) · [Automation](#automation) · [Project structure](#project-structure) · [FAQ](#faq)

<code>python -m pipeline.run && streamlit run app.py</code>

</div>

> [!NOTE]
> **Live & Self-Updating:** Every 6 hours, GitHub Actions runs the ETL pipeline, validates incoming observations from the [Open-Meteo API](https://open-meteo.com/), upserts deduplicated records into DuckDB & Parquet, and commits the refreshed dataset back to `main`—keeping the [Streamlit Community Cloud dashboard](https://liveweatherpipeline.streamlit.app/) up to date automatically.

<div align="center">

<br />

<img src="assests/dashboard.png" alt="LiveWeatherPipeLine Streamlit Dashboard showing global weather KPIs, temperature trends, wind speeds, and latest snapshot table" width="1100" />

</div>

---

## How It Works (In Plain English)

Imagine you wanted a live weather board for 5 cities around the world, **without ever having to look up the weather or update a spreadsheet yourself.** This project is a **robot weather reporter** that does the entire job automatically, 24/7:

1. **The Messenger (`extract.py`)** — Every 6 hours, it visits a free public weather service (Open-Meteo) and asks for the current temperature, wind, humidity, and pressure in Copenhagen, London, New York, Singapore, and Tokyo.
2. **The Quality Inspector (`validate.py`)** — Before saving anything, it double-checks the numbers to make sure nothing is broken or nonsensical (e.g., humidity isn't `150%`). Bad data is blocked at the door.
3. **The Organizer (`transform.py`)** — It standardizes every timestamp to the same clock (UTC), calculates how much colder or warmer it *feels* compared to the actual temperature, and labels wind speeds as **Calm**, **Breezy**, or **Windy**.
4. **The Filing Cabinet (`load.py`)** — It saves the clean report into a fast digital filing cabinet (`DuckDB` + `Parquet`) and is smart enough **never to save duplicate copies** if it checks the same hour twice.
5. **The TV Screen (`app.py`)** — Anyone can open [liveweatherpipeline.streamlit.app](https://liveweatherpipeline.streamlit.app/) in their browser to explore the latest numbers, trends, and a world map—or click a button to fetch a fresh snapshot on the spot.
6. **The Alarm Clock (`.github/workflows/etl.yml`)** — GitHub wakes the robot up every 6 hours, runs all the steps above, and saves the new data—even when your laptop is turned off.

---

## Why This Project?

Most beginner data portfolios stop at static CSV notebooks. **LiveWeatherPipeLine** demonstrates end-to-end data engineering and analytics practices in a clean, reproducible Python codebase:

| Capability | Implementation | Why It Matters |
| :--- | :--- | :--- |
| **Resilient Extraction** | `httpx` with retries + `truststore` OS-native TLS | Handles transient network errors and corporate SSL proxies cleanly |
| **Data Quality Gate** | `Pydantic v2` schema & physical bounds validation | Quarantines malformed records before they corrupt downstream analytics |
| **Fast Transformation** | `Polars` vectorized expressions & UTC casting | Computes derived features (`feels_like_delta_c`, `wind_category`) cleanly |
| **Idempotent Storage** | `DuckDB` upsert + sorted `Parquet` snapshot | Re-running the pipeline never creates duplicate `(city, observation_time)` rows |
| **Automated Ops** | GitHub Actions (`ci.yml` + `etl.yml`) | Runs `ruff` + `pytest` on every push and refreshes data every 6 hours |
| **Interactive UI** | `Streamlit` + `Altair` + custom dual light/dark theme | Responsive KPIs, sparklines, map view, and 1-click live refresh |

---

## Architecture

```mermaid
flowchart LR
    API["Open-Meteo REST API"] -->|httpx + retries| E["Extract\nsrc/pipeline/extract.py"]
    E -->|raw JSON| V["Validate\nsrc/pipeline/validate.py"]
    V -->|Pydantic v2| T["Transform\nsrc/pipeline/transform.py"]
    T -->|Polars DataFrame| L["Load\nsrc/pipeline/load.py"]
    L -->|idempotent upsert| D[("DuckDB + Parquet\ndata/processed/")]
    D -->|cached SQL read| UI["Streamlit + Altair\napp.py"]
    GHA["GitHub Actions\n(Every 6h)"] -->|triggers| E
```

---

## Quick Start

### 1. Clone and install

```bash
git clone https://github.com/princebehe/LiveWeatherPipeLine.git
cd LiveWeatherPipeLine

python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -e ".[dev]"
```

### 2. Run tests and linter

```bash
ruff check src tests app.py
pytest -v
```

### 3. Run the ETL pipeline & launch the dashboard

```bash
python -m pipeline.run
streamlit run app.py
```

---

## Pipeline Stages

1. **Extract (`src/pipeline/extract.py`)**
   Fetches current weather metrics for configured cities (`Copenhagen`, `London`, `New York`, `Singapore`, `Tokyo`) from Open-Meteo using `httpx` with automatic retries (`retries=3`) and `truststore` TLS verification.
2. **Validate (`src/pipeline/validate.py`)**
   Validates each record against `WeatherObservation` (`Pydantic v2`), enforcing realistic bounds (e.g., humidity `0–100%`, wind `0–400 km/h`, pressure `800–1100 hPa`) and separating valid rows from rejected rows.
3. **Transform (`src/pipeline/transform.py`)**
   Converts timestamps to UTC `Datetime`, computes `feels_like_delta_c` (`apparent_temperature_c - temperature_c`), classifies wind into `Calm` / `Breezy` / `Windy`, and deduplicates within the batch.
4. **Load (`src/pipeline/load.py`)**
   Connects to `data/processed/weather.duckdb`, deletes any matching `(city, observation_time)` keys, inserts the new batch, and exports a sorted `data/processed/weather_observations.parquet` snapshot.

---

## Data Schema

| Column | Type | Source / Rule |
| :--- | :--- | :--- |
| `city` | `String` | Configured city name (non-empty) |
| `latitude` / `longitude` | `Float64` | Coordinates (`-90..90`, `-180..180`) |
| `observation_time` | `Datetime(UTC)` | API observation timestamp |
| `temperature_c` | `Float64` | 2m air temperature (`-90..65 °C`) |
| `apparent_temperature_c` | `Float64` | Feels-like temperature (`-100..75 °C`) |
| `feels_like_delta_c` | `Float64` | **Derived:** `apparent_temperature_c - temperature_c` |
| `humidity_pct` | `Float64` | Relative humidity (`0..100%`) |
| `precipitation_mm` | `Float64` | Precipitation (`>= 0 mm`) |
| `wind_speed_kmh` | `Float64` | 10m wind speed (`0..400 km/h`) |
| `wind_category` | `String` | **Derived:** `Calm` (<12), `Breezy` (12–30), `Windy` (>=30) |
| `surface_pressure_hpa` | `Float64` | Surface pressure (`800..1100 hPa`) |
| `ingested_at` | `Datetime(UTC)` | UTC timestamp when the batch was fetched |

---

## Automation

- **Continuous Integration ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)):** Runs `ruff check` and `pytest -v` on every push and pull request to `main`.
- **Scheduled ETL ([`.github/workflows/etl.yml`](.github/workflows/etl.yml)):** Runs every 6 hours (`0 */6 * * *`) or on manual `workflow_dispatch`, executes `python -m pipeline.run`, and commits updated `data/processed/` files if new observations were added.

---

## Project Structure

```text
LiveWeatherPipeLine/
├── .github/workflows/
│   ├── ci.yml                  # Automated ruff lint + pytest checks
│   └── etl.yml                 # 6-hour scheduled ETL + auto-commit
├── .streamlit/
│   └── config.toml             # Dual light/dark dashboard theme
├── assests/
│   └── dashboard.png           # Dashboard screenshot
├── data/processed/
│   ├── weather.duckdb          # Persistent DuckDB store
│   └── weather_observations.parquet
├── src/pipeline/
│   ├── extract.py              # Open-Meteo API client
│   ├── validate.py             # Pydantic schema validation
│   ├── transform.py            # Polars feature engineering
│   ├── load.py                 # Idempotent DuckDB + Parquet loader
│   └── run.py                  # Pipeline entrypoint
├── tests/
│   └── test_pipeline.py        # Unit tests (validation, transform, idempotency)
├── app.py                      # Streamlit + Altair showcase dashboard
├── pyproject.toml              # Package metadata, ruff & pytest config
└── requirements.txt            # Streamlit Community Cloud dependencies
```

---

## FAQ

<details>
<summary><strong>How do I track different cities?</strong></summary>

Edit `DEFAULT_CITIES` in `src/pipeline/extract.py` with your desired city names and coordinates, then run `python -m pipeline.run`.

</details>

<details>
<summary><strong>Why does the extractor use <code>truststore</code>?</strong></summary>

On corporate Windows/macOS networks with TLS inspection, Python's default `certifi` bundle can fail with `CERTIFICATE_VERIFY_FAILED`. `truststore` delegates certificate verification to the operating system's native trust store without disabling HTTPS security.

</details>

<details>
<summary><strong>What happens if the pipeline runs twice in the same hour?</strong></summary>

`src/pipeline/load.py` deduplicates on `(city, observation_time)` inside DuckDB before exporting Parquet, so repeated runs are completely idempotent.

</details>
