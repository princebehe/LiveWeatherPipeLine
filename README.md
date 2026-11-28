# Self-Updating Live Data Pipeline & Dashboard

[![Live Dashboard](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://liveweatherpipeline.streamlit.app/)

**Live App:** https://liveweatherpipeline.streamlit.app/

![Live Weather Dashboard](assests/dashboard.png)

An automated, zero-API-key data pipeline that ingests live weather observations from the [Open-Meteo API](https://open-meteo.com/), validates schemas with **Pydantic**, transforms data with **Polars**, stores deduplicated history in **DuckDB + Parquet**, and serves a live **Streamlit + Altair** dashboard refreshed on a schedule via **GitHub Actions**.

## Architecture

```text
Open-Meteo API ──▶ extract.py (httpx) ──▶ validate.py (Pydantic)
                                                │
                                                ▼
Streamlit + Altair (app.py) ◀── DuckDB / Parquet ◀── transform.py (Polars)
```

## Quickstart

```bash
# 1. Create virtual environment & install
python -m venv .venv
.venv\Scripts\activate  # On macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"

# 2. Run unit tests
pytest -v

# 3. Fetch live data and update DuckDB + Parquet
python -m pipeline.run

# 4. Launch dashboard
streamlit run app.py
```

## Next Customizations
- Swap `DEFAULT_CITIES` in `src/pipeline/extract.py` for your own cities or add air-quality endpoints.
