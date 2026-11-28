from __future__ import annotations

from pipeline.extract import extract_all
from pipeline.load import save_observations
from pipeline.transform import transform_observations
from pipeline.validate import validate_records


def run_pipeline() -> None:
    """Execute the full Extract -> Validate -> Transform -> Load pipeline."""
    raw_records = extract_all()
    valid, rejected = validate_records(raw_records)

    if rejected:
        print(f"Warning: {len(rejected)} record(s) failed validation.")
        for item in rejected:
            print(f"  Rejected: {item['error']}")

    df = transform_observations(valid)
    total_rows = save_observations(df)
    print(f"Loaded {len(df)} new/updated rows. Total rows in store: {total_rows}.")


if __name__ == "__main__":
    run_pipeline()
