"""Tests for the numeric reconciliation module.

These tests confirm that independent source representations of the same quantity
are compared without allocation or silent correction, and that the audit trail
classifies each check as PASS or REVIEW.
"""

from __future__ import annotations

import unittest

import pandas as pd

from src import reconciliation


class ReconciliationTests(unittest.TestCase):
    def make_daily_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "date": pd.to_datetime(["2022-07-22", "2022-07-22", "2022-07-26", "2022-07-26"]),
                "product_type_l": [3, 5, 3, 5],
                "production_units": [2849, 907, 2243, 892],
                "liters_produced": [8547, 4535, 6729, 4460],
                "monitored_hours": [8.814150, 5.004652, 4.500209, 3.586912],
                "operating_hours": [5.063846, 1.441111, 1.820954, 1.355976],
                "downtime_hours": [3.750304, 3.563541, 2.679255, 2.230936],
                "time_reconciliation_variance_h": [0.0, 0.0, 0.0, 0.0],
                "production_start_ts": pd.to_datetime(
                    [
                        "2022-07-22 11:58:03",
                        "2022-07-22 10:45:06",
                        "2022-07-26 13:17:44",
                        "2022-07-26 12:34:01",
                    ]
                ),
                "production_end_ts": pd.to_datetime(
                    [
                        "2022-07-22 20:46:54",
                        "2022-07-22 15:45:22",
                        "2022-07-26 17:47:45",
                        "2022-07-26 16:09:14",
                    ]
                ),
            }
        )

    def make_line_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "date": pd.to_datetime(["2022-07-22", "2022-07-26"]),
                "production_units": [3756, 3135],
                "litres_produced": [13082, 11189],
                "monitored_hours": [13.818802, 8.087121],
                "operating_hours": [6.504957, 3.176930],
                "downtime_hours": [7.313845, 4.910191],
            }
        )

    def make_hourly_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "source_coverage": ["Both", "Both", "Output only", "Operations only"],
                "production_units_reported": [425.0, 6.0, 3.0, 0.0],
            }
        )

    def make_events_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "downtime_id": ["d1", "d2", "d3", "d4", "d5"],
                "date": pd.to_datetime(
                    ["2022-07-22", "2022-07-22", "2022-07-22", "2022-07-26", "2022-01-13"]
                ),
                "is_production_day": [True, True, True, True, False],
                "reported_duration_minutes": [5.0, 20.0, 1.0, 18.0, 3.0],
                "calculated_duration_minutes": [5.0, 20.0, 1.0, 18.0, 3.0],
            }
        )

    def make_monthly_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "year_month": ["2022-07", "2022-07"],
                "production_units": [3756, 3135],
            }
        )

    def make_date_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            {"date": pd.to_datetime(["2022-07-22", "2022-07-23", "2022-07-26"])}
        )

    def build_report(self) -> pd.DataFrame:
        return reconciliation.build_reconciliation_report(
            self.make_daily_frame(),
            self.make_line_frame(),
            self.make_hourly_frame(),
            self.make_events_frame(),
            self.make_monthly_frame(),
            self.make_date_frame(),
        )

    def test_report_has_required_columns(self):
        report = self.build_report()
        expected = {
            "check_id",
            "check_name",
            "left_source",
            "left_value",
            "right_source",
            "right_value",
            "variance",
            "variance_pct",
            "tolerance",
            "unit",
            "status",
            "notes",
        }
        self.assertTrue(expected.issubset(set(report.columns)))
        self.assertGreater(len(report), 0)

    def test_output_reconciliation_retains_gap_without_allocation(self):
        report = self.build_report()
        row = report[report["check_id"] == "daily_vs_hourly_output"].iloc[0]
        # Daily sum = 2849 + 907 + 2243 + 892 = 6891; hourly reported = 425 + 6 + 3 + 0 = 434
        self.assertAlmostEqual(float(row["left_value"]), 6891, places=6)
        self.assertAlmostEqual(float(row["right_value"]), 434, places=6)
        self.assertAlmostEqual(float(row["variance"]), 6457, places=6)
        self.assertEqual(row["status"], "REVIEW")

    def test_litres_reconciliation_passes_exact_identity(self):
        report = self.build_report()
        row = report[report["check_id"] == "litres_vs_units"].iloc[0]
        self.assertEqual(row["status"], "PASS")
        self.assertAlmostEqual(float(row["variance"]), 0.0, places=6)

    def test_event_duration_reconciliation_passes(self):
        report = self.build_report()
        row = report[report["check_id"] == "event_duration"].iloc[0]
        self.assertEqual(row["status"], "PASS")
        self.assertAlmostEqual(float(row["variance"]), 0.0, places=6)

    def test_downtime_reconciliation_flags_outside_coverage_events(self):
        report = self.build_report()
        row = report[report["check_id"] == "production_day_event_coverage"].iloc[0]
        # One event (d5) is outside production coverage; 5 total events
        self.assertAlmostEqual(float(row["left_value"]), 4, places=6)
        self.assertAlmostEqual(float(row["right_value"]), 5, places=6)

    def test_statuses_are_pass_or_review_only(self):
        report = self.build_report()
        self.assertTrue(set(report["status"]).issubset({"PASS", "REVIEW"}))


if __name__ == "__main__":
    unittest.main()
