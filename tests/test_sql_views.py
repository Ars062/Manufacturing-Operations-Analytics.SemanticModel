"""Tests for the SQLite analytical views created by the ETL.

These tests connect to `data/manufacturing_analytics.sqlite` and confirm that
the structured views return aggregates consistent with the processed CSV facts.
They do not require a PostgreSQL server; they validate the same schema shape the
SQL files target.
"""

from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SQLITE_PATH = ROOT / "data" / "manufacturing_analytics.sqlite"


def connect() -> sqlite3.Connection:
    connection = sqlite3.connect(SQLITE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


class SqlViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = connect()

    @classmethod
    def tearDownClass(cls):
        cls.connection.close()

    def _scalar(self, query):
        row = self.connection.execute(query).fetchone()
        return row[0] if row else None

    def test_tables_exist(self):
        tables = {
            row["name"]
            for row in self.connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        for expected in (
            "dim_date",
            "dim_product",
            "fact_daily_production",
            "fact_hourly_performance",
            "fact_daily_line_performance",
            "fact_downtime_events",
            "monthly_summary",
            "data_quality_report",
            "reconciliation_report",
            "kpi_catalogue",
        ):
            self.assertIn(expected, tables)

    def test_views_exist(self):
        views = {
            row["name"]
            for row in self.connection.execute(
                "SELECT name FROM sqlite_master WHERE type='view'"
            )
        }
        for expected in (
            "vw_daily_line_performance",
            "vw_monthly_performance",
            "vw_reconciliation",
            "vw_kpi_catalogue",
            "vw_downtime_profile",
        ):
            self.assertIn(expected, views)

    def test_daily_line_output_matches_daily_fact(self):
        line_units = self._scalar(
            "SELECT SUM(production_units) FROM fact_daily_line_performance"
        )
        fact_units = self._scalar("SELECT SUM(production_units) FROM fact_daily_production")
        self.assertEqual(line_units, fact_units)

    def test_line_days_equal_production_days(self):
        line_days = self._scalar("SELECT COUNT(*) FROM fact_daily_line_performance")
        prod_days = self._scalar(
            "SELECT COUNT(DISTINCT date_key) FROM fact_daily_production"
        )
        self.assertEqual(line_days, prod_days)

    def test_downtime_profile_rows(self):
        rows = self.connection.execute(
            "SELECT COUNT(*) AS n FROM vw_downtime_profile"
        ).fetchone()["n"]
        self.assertGreater(rows, 0)

    def test_reconciliation_statuses_valid(self):
        statuses = {
            row["status"]
            for row in self.connection.execute(
                "SELECT status FROM reconciliation_report"
            )
        }
        self.assertTrue(statuses.issubset({"PASS", "REVIEW"}))

    def test_kpi_catalogue_marks_unsupported(self):
        unsupported = self.connection.execute(
            "SELECT COUNT(*) AS n FROM kpi_catalogue WHERE support_status = 'Not supported'"
        ).fetchone()["n"]
        supported = self.connection.execute(
            "SELECT COUNT(*) AS n FROM kpi_catalogue WHERE support_status = 'Supported'"
        ).fetchone()["n"]
        self.assertGreater(unsupported, 0)
        self.assertGreater(supported, 0)


if __name__ == "__main__":
    unittest.main()
