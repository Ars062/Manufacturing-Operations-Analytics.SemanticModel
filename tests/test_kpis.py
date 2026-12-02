"""Tests for the KPI calculation module.

These tests lock the analytical definitions in src/kpis.py and confirm that
none of the measures fabricate unsupported business data.
"""

from __future__ import annotations

import math
import unittest

import pandas as pd

from src import kpis


class KpiCalculationTests(unittest.TestCase):
    def make_daily_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "date": [
                    pd.Timestamp("2022-07-22"),
                    pd.Timestamp("2022-07-22"),
                    pd.Timestamp("2022-07-26"),
                ],
                "product_type_l": [3, 3, 3],
                "production_units": [2849, 2243, 754],
                "liters_produced": [8547, 6729, 2262],
                "monitored_hours": [8.814150, 4.500209, 3.022822],
                "operating_hours": [5.063846, 1.820954, 0.813470],
                "downtime_hours": [3.750304, 2.679255, 2.209352],
                "production_start_ts": [
                    pd.Timestamp("2022-07-22 11:58:03"),
                    pd.Timestamp("2022-07-22 13:17:44"),
                    pd.Timestamp("2022-07-26 13:17:44"),
                ],
                "production_end_ts": [
                    pd.Timestamp("2022-07-22 20:46:54"),
                    pd.Timestamp("2022-07-22 17:47:45"),
                    pd.Timestamp("2022-07-26 16:33:58"),
                ],
            }
        )

    def make_events_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "downtime_id": ["d1", "d2", "d3", "d4"],
                "date": [
                    pd.Timestamp("2022-07-22"),
                    pd.Timestamp("2022-07-22"),
                    pd.Timestamp("2022-07-26"),
                    pd.Timestamp("2022-07-26"),
                ],
                "is_production_day": [True, True, True, True],
                "reported_duration_minutes": [5.0, 20.0, 1.0, 18.0],
            }
        )

    def test_safe_divide_returns_nan_on_zero(self):
        self.assertTrue(math.isnan(kpis.safe_divide(10, 0)))
        self.assertTrue(math.isnan(kpis.safe_divide(10, None)))

    def test_weighted_ratio_is_not_an_average_of_ratios(self):
        numerator = pd.Series([100, 1])
        denominator = pd.Series([200, 1])
        self.assertAlmostEqual(kpis.weighted_ratio(numerator, denominator), 101 / 201, places=9)

    def test_long_stop_metrics_counts_and_shares(self):
        metrics = kpis.long_stop_metrics([5.0, 5.0, 20.0, 30.0, 1.0])
        self.assertEqual(metrics["event_count"], 5)
        self.assertEqual(metrics["long_stop_events"], 2)
        self.assertAlmostEqual(metrics["long_stop_event_rate"], 2 / 5, places=9)
        self.assertAlmostEqual(metrics["long_stop_minutes"], 50.0, places=9)
        self.assertAlmostEqual(metrics["long_stop_downtime_share"], 50 / 61, places=9)

    def test_long_stop_metrics_empty_series(self):
        metrics = kpis.long_stop_metrics([])
        self.assertEqual(metrics["event_count"], 0)
        self.assertTrue(math.isnan(metrics["median_minutes"]))
        self.assertTrue(math.isnan(metrics["p90_minutes"]))

    def test_build_daily_line_performance_preserves_output(self):
        daily = self.make_daily_frame()
        events = self.make_events_frame()
        line = kpis.build_daily_line_performance(daily, events)

        self.assertEqual(len(line), 2)
        self.assertEqual(int(line["production_units"].sum()), int(daily["production_units"].sum()))
        self.assertEqual(int(line["litres_produced"].sum()), int(daily["liters_produced"].sum()))
        self.assertEqual(line.columns[0], "date_key")

    def test_build_daily_line_computes_efficiency_and_shares(self):
        daily = self.make_daily_frame()
        events = self.make_events_frame()
        line = kpis.build_daily_line_performance(daily, events)

        row = line.iloc[0]
        eff = row["operating_hours"] / row["monitored_hours"]
        self.assertAlmostEqual(float(row["operational_efficiency"]), eff, places=9)
        share = row["downtime_hours"] / row["monitored_hours"]
        self.assertAlmostEqual(float(row["downtime_share"]), share, places=9)

    def test_build_daily_line_long_stop_columns_exist(self):
        daily = self.make_daily_frame()
        events = self.make_events_frame()
        line = kpis.build_daily_line_performance(daily, events)

        expected = {
            "long_stop_events",
            "long_stop_minutes",
            "long_stop_event_rate",
            "long_stop_downtime_share",
            "events_per_operating_hour",
            "rolling_7_production_day_output",
            "cumulative_production_units",
        }
        self.assertTrue(expected.issubset(set(line.columns)))

    def test_build_monthly_performance_matches_daily_aggregates(self):
        daily = self.make_daily_frame()
        events = self.make_events_frame()
        line = kpis.build_daily_line_performance(daily, events)
        monthly = kpis.build_monthly_performance(line)

        self.assertAlmostEqual(float(monthly["production_units"].sum()), float(daily["production_units"].sum()), places=6)
        self.assertAlmostEqual(float(monthly["monitored_hours"].sum()), float(daily["monitored_hours"].sum()), places=6)
        self.assertAlmostEqual(float(monthly["operating_hours"].sum()), float(daily["operating_hours"].sum()), places=6)

    def test_build_kpi_catalogue_classifies_unsupported_measures(self):
        catalogue = kpis.build_kpi_catalogue()
        supported = catalogue[catalogue["support_status"] == "Supported"]
        unsupported = catalogue[catalogue["support_status"] == "Not supported"]

        self.assertGreater(len(supported), 0)
        self.assertGreater(len(unsupported), 0)
        self.assertIn("oee", set(unsupported["kpi_id"]))
        self.assertIn("defect_rate", set(unsupported["kpi_id"]))
        self.assertIn("production_cost", set(unsupported["kpi_id"]))
        self.assertIn("production_target_attainment", set(unsupported["kpi_id"]))
        self.assertIn("capacity_utilisation", set(unsupported["kpi_id"]))

        self.assertTrue(unsupported["source_fields"].str.contains("No target").any())
        self.assertTrue(unsupported["source_fields"].str.contains("No cost").any())
        self.assertTrue(unsupported["source_fields"].str.contains("No inspection").any())


if __name__ == "__main__":
    unittest.main()
