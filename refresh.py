"""
CWS Task 2 - Repeatable Simulated Data Refresh
Project: Communications Analytics Dashboard (Team: The Ronins)

IMPORTANT:
This script generates SIMULATED test data only.
It does NOT connect to Google Analytics 4 (GA4) or any CWS account.
All records are explicitly labelled as SIMULATED_TEST_DATA_NOT_LIVE.
"""

import csv
from datetime import datetime
from pathlib import Path

# Constants
SIMULATED_SOURCE_NAME = "SIMULATED_TEST_DATA_NOT_LIVE"
EXPECTED_COLUMNS = [
    "reporting_month",
    "website_sessions",
    "source_name",
    "refresh_timestamp",
]
DEFAULT_CSV_PATH = Path(__file__).resolve().parent / "data" / "website_sessions.csv"


def get_simulated_sessions(refresh_timestamp: str) -> list[dict]:
    """
    Generate a small, clearly labelled simulated monthly Website Sessions dataset.
    No external API or credentials are used.
    """
    simulated_months = [
        ("2026-07", 1120),
        ("2026-08", 1245),
        ("2026-09", 1190),
        ("2026-10", 1360),
        ("2026-11", 1415),
        ("2026-12", 1490),
    ]

    records = []
    for month, sessions in simulated_months:
        records.append(
            {
                "reporting_month": month,
                "website_sessions": sessions,
                "source_name": SIMULATED_SOURCE_NAME,
                "refresh_timestamp": refresh_timestamp,
            }
        )
    return records


def validate_records(records: list[dict]) -> None:
    """
    Validate all incoming records before writing to disk.
    Raises ValueError with a safe, clear message if any record is invalid.
    Never exposes credentials or secrets.
    """
    if not isinstance(records, list) or len(records) == 0:
        raise ValueError("Validation Error: Dataset must be a non-empty list of records.")

    required_keys = {"reporting_month", "website_sessions", "source_name", "refresh_timestamp"}

    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            raise ValueError(f"Validation Error: Record #{index} must be a dictionary.")

        # Check for missing required fields
        missing = required_keys - set(record.keys())
        if missing:
            missing_list = ", ".join(sorted(missing))
            raise ValueError(
                f"Validation Error: Record #{index} is missing required field(s): {missing_list}."
            )

        # Check reporting_month format (YYYY-MM)
        month = str(record["reporting_month"]).strip()
        if not month:
            raise ValueError(f"Validation Error: Record #{index} has an empty reporting_month.")
        try:
            datetime.strptime(month, "%Y-%m")
        except ValueError as exc:
            raise ValueError(
                f"Validation Error: Record #{index} has invalid reporting_month '{month}'. Expected YYYY-MM."
            ) from exc

        # Check website_sessions is a non-negative integer (reject booleans too)
        sessions = record["website_sessions"]
        if isinstance(sessions, bool) or not isinstance(sessions, int):
            raise ValueError(
                f"Validation Error: Record #{index} website_sessions must be an integer."
            )
        if sessions < 0:
            raise ValueError(
                f"Validation Error: Record #{index} has a negative website_sessions value ({sessions})."
            )

        # Check source_name and refresh_timestamp are non-empty
        if not str(record["source_name"]).strip():
            raise ValueError(f"Validation Error: Record #{index} has an empty source_name.")
        if not str(record["refresh_timestamp"]).strip():
            raise ValueError(f"Validation Error: Record #{index} has an empty refresh_timestamp.")


def load_existing_records(csv_path: Path) -> dict[str, dict]:
    """
    Load existing records from CSV keyed by reporting_month so updates
    replace matching months instead of creating duplicate rows.
    """
    existing: dict[str, dict] = {}
    if not csv_path.exists():
        return existing

    with csv_path.open(mode="r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            month = row.get("reporting_month", "").strip()
            if month:
                existing[month] = {
                    "reporting_month": month,
                    "website_sessions": int(row["website_sessions"]),
                    "source_name": row["source_name"],
                    "refresh_timestamp": row["refresh_timestamp"],
                }
    return existing


def refresh_data(
    csv_path: Path = DEFAULT_CSV_PATH,
    records: list[dict] | None = None,
) -> tuple[Path, str, int]:
    """
    Validate incoming simulated records, merge them with existing CSV records
    (updating by reporting_month), and write the result safely to csv_path.

    Returns:
        (csv_path, refresh_timestamp, total_row_count)
    """
    refresh_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    incoming = get_simulated_sessions(refresh_timestamp) if records is None else records

    # Step 1: Validate BEFORE touching any existing file on disk.
    validate_records(incoming)

    # Step 2: Load existing records and upsert by reporting_month.
    merged = load_existing_records(csv_path)
    for item in incoming:
        month = str(item["reporting_month"]).strip()
        merged[month] = {
            "reporting_month": month,
            "website_sessions": item["website_sessions"],
            "source_name": str(item["source_name"]).strip(),
            "refresh_timestamp": str(item["refresh_timestamp"]).strip(),
        }

    # Step 3: Sort chronologically by reporting_month.
    sorted_rows = [merged[m] for m in sorted(merged.keys())]

    # Step 4: Ensure parent directory exists and write cleanly.
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open(mode="w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=EXPECTED_COLUMNS)
        writer.writeheader()
        writer.writerows(sorted_rows)

    return csv_path, refresh_timestamp, len(sorted_rows)


def main() -> None:
    """Entry point when running `python refresh.py`."""
    print("Starting CWS Task 2 simulated data refresh...")
    print(f"Source mode: {SIMULATED_SOURCE_NAME} (no live CWS/GA4 connection)")

    try:
        output_path, timestamp, row_count = refresh_data()
        print("Refresh completed successfully!")
        print(f"Updated file: {output_path}")
        print(f"Total monthly records: {row_count}")
        print(f"Last successful simulated refresh: {timestamp}")
    except ValueError as err:
        print(f"Refresh failed: {err}")
        raise SystemExit(1)
    except OSError as err:
        print(f"File system error during refresh: {err}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
