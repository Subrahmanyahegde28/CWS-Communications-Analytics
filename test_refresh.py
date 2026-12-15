"""
CWS Task 2 - Automated Tests for Success and Failure Handling
Project: Communications Analytics Dashboard (Team: The Ronins)

Run with:
    python test_refresh.py
"""

import csv
import tempfile
import unittest
from pathlib import Path

from refresh import (
    EXPECTED_COLUMNS,
    SIMULATED_SOURCE_NAME,
    get_simulated_sessions,
    refresh_data,
)


class TestWebsiteSessionsRefresh(unittest.TestCase):
    """Tests both successful simulated refresh and safe failure handling."""

    def test_1_successful_refresh_creates_and_updates_without_duplicates(self):
        """
        Test 1 - Successful refresh:
        - Creates the CSV file with valid simulated data
        - Verifies expected columns exist
        - Verifies source is labelled SIMULATED_TEST_DATA_NOT_LIVE
        - Verifies running refresh again updates rows instead of duplicating them
        """
        with tempfile.TemporaryDirectory() as tmp_dir:
            test_csv = Path(tmp_dir) / "data" / "website_sessions.csv"

            # First run
            out_path, ts1, count1 = refresh_data(csv_path=test_csv)
            self.assertTrue(out_path.exists(), "CSV file should be created.")
            self.assertEqual(count1, 6, "Should contain 6 simulated monthly records.")

            # Second run (repeatable update check)
            _, ts2, count2 = refresh_data(csv_path=test_csv)
            self.assertEqual(count2, 6, "Repeat refresh must not create duplicate monthly rows.")

            with test_csv.open(mode="r", newline="", encoding="utf-8") as file:
                reader = csv.DictReader(file)
                self.assertEqual(
                    reader.fieldnames,
                    EXPECTED_COLUMNS,
                    "CSV header columns must match EXPECTED_COLUMNS.",
                )
                rows = list(reader)
                self.assertEqual(len(rows), 6)
                for row in rows:
                    self.assertEqual(row["source_name"], SIMULATED_SOURCE_NAME)
                    self.assertEqual(row["refresh_timestamp"], ts2)

        print("[PASS] Test 1: Successful refresh verified (CSV created, columns valid, source simulated, no duplicates).")

    def test_2_failure_handling_preserves_last_valid_csv(self):
        """
        Test 2 - Failure handling:
        - Tests invalid input (negative session count and missing required field)
        - Verifies a clear ValueError message is raised
        - Verifies no credentials or secrets are exposed
        - Verifies invalid data does NOT overwrite the last valid CSV file
        """
        with tempfile.TemporaryDirectory() as tmp_dir:
            test_csv = Path(tmp_dir) / "data" / "website_sessions.csv"

            # Create a valid baseline CSV first
            refresh_data(csv_path=test_csv)
            original_content = test_csv.read_text(encoding="utf-8")

            # Case A: Negative session count
            bad_negative = get_simulated_sessions("2026-12-14 22:00:00")
            bad_negative[0]["website_sessions"] = -50

            with self.assertRaises(ValueError) as ctx_neg:
                refresh_data(csv_path=test_csv, records=bad_negative)
            err_msg_neg = str(ctx_neg.exception)
            self.assertIn("negative", err_msg_neg.lower())
            self.assertNotIn("api_key", err_msg_neg.lower())
            self.assertNotIn("password", err_msg_neg.lower())

            # Case B: Missing required field
            bad_missing = get_simulated_sessions("2026-12-14 22:00:00")
            del bad_missing[1]["reporting_month"]

            with self.assertRaises(ValueError) as ctx_miss:
                refresh_data(csv_path=test_csv, records=bad_missing)
            err_msg_miss = str(ctx_miss.exception)
            self.assertIn("missing required field", err_msg_miss.lower())

            # Confirm original valid CSV was NOT overwritten
            after_content = test_csv.read_text(encoding="utf-8")
            self.assertEqual(
                after_content,
                original_content,
                "Invalid data must never overwrite the last valid CSV file.",
            )

        print("[PASS] Test 2: Failure handling verified (clear errors, no secrets exposed, valid CSV preserved).")


if __name__ == "__main__":
    print("Running CWS Task 2 automated tests...")
    unittest.main(verbosity=2)
