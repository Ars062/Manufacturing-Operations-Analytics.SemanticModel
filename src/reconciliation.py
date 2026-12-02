"""Numeric reconciliation checks for the manufacturing analytics pipeline.

The checks compare independent source representations of the same quantity.
Differences are retained and disclosed; they are never allocated or forced to
zero.  ``PASS`` means the quantities agree within the stated tolerance.
``REVIEW`` means an analyst must understand the source condition before using
the affected KPI.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


RECONCILIATION_COLUMNS = [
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
]


def _status(variance: float, tolerance: float) -> str:
    if tolerance is None or pd.isna(tolerance):
        return "INFO"
    return "PASS" if abs(variance) <= tolerance else "REVIEW"


def _row(
    check_id: str,
    check_name: str,
    left_source: str,
    left_value: float,
    right_source: str,
    right_value: float,
    tolerance: float,
    unit: str,
    notes: str,
) -> dict:
    variance = float(left_value) - float(right_value)
    variance_pct = (
        variance / float(right_value)
        if right_value not in (0, None) and not pd.isna(right_value)
        else float("nan")
    )
    return {
        "check_id": check_id,
        "check_name": check_name,
        "left_source": left_source,
        "left_value": round(float(left_value), 6),
        "right_source": right_source,
        "right_value": round(float(right_value), 6),
        "variance": round(variance, 6),
        "variance_pct": round(variance_pct, 8) if not pd.isna(variance_pct) else np.nan,
        "tolerance": round(float(tolerance), 6),
        "unit": unit,
        "status": _status(variance, tolerance),
        "notes": notes,
    }


def build_reconciliation_report(
    daily: pd.DataFrame,
    line_daily: pd.DataFrame,
    hourly: pd.DataFrame,
    events: pd.DataFrame,
    monthly: pd.DataFrame,
    dim_date: pd.DataFrame,
) -> pd.DataFrame:
    """Build the auditable numeric reconciliation table."""
    production_events = events[events["is_production_day"].astype(bool)]

    daily_units = float(daily["production_units"].sum())
    hourly_units = float(hourly["production_units_reported"].sum())
    daily_downtime_minutes = float(daily["downtime_hours"].sum()) * 60
    event_minutes = float(production_events["reported_duration_minutes"].sum())
    daily_litres = float(daily["liters_produced"].sum())
    derived_litres = float(
        (daily["production_units"] * daily["product_type_l"]).sum()
    )
    reported_event_minutes = float(events["reported_duration_minutes"].sum())
    calculated_event_minutes = float(events["calculated_duration_minutes"].sum())

    rows = [
        _row(
            "daily_vs_hourly_output",
            "Daily production units vs hourly reported output",
            "fact_daily_production",
            daily_units,
            "fact_hourly_performance",
            hourly_units,
            0.0,
            "units",
            "The two source sheets do not fully reconcile; 13 output-only hours "
            "remain visible in source_coverage. No output was allocated.",
        ),
        _row(
            "daily_vs_event_downtime",
            "Daily paused time vs production-day event duration",
            "fact_daily_production (downtime_hours × 60)",
            daily_downtime_minutes,
            "fact_downtime_events (production days only)",
            event_minutes,
            0.0,
            "minutes",
            "Event timing and daily pause accounting do not fully reconcile. "
            "Events outside production coverage are excluded from this comparison.",
        ),
        _row(
            "litres_vs_units",
            "Published litres vs units × container size",
            "fact_daily_production.liters_produced",
            daily_litres,
            "production_units × product_type_l",
            derived_litres,
            0.001,
            "litres",
            "Exact source-level identity; zero variance is expected.",
        ),
        _row(
            "event_duration",
            "Reported event duration vs timestamp-derived duration",
            "reported_duration_minutes",
            reported_event_minutes,
            "calculated_duration_minutes",
            calculated_event_minutes,
            0.01,
            "minutes",
            "Independent duration calculation; zero variance is expected.",
        ),
        _row(
            "monthly_vs_daily_units",
            "Monthly summary units vs daily fact units",
            "monthly_summary",
            float(monthly["production_units"].sum()),
            "fact_daily_production",
            daily_units,
            0.0,
            "units",
            "Derived-table reconciliation.",
        ),
        _row(
            "line_vs_daily_units",
            "Daily line fact units vs date × product fact units",
            "fact_daily_line_performance",
            float(line_daily["production_units"].sum()),
            "fact_daily_production",
            daily_units,
            0.0,
            "units",
            "Aggregation from date × product to date grain must preserve output.",
        ),
        _row(
            "production_day_event_coverage",
            "Events on production days vs all source events",
            "fact_downtime_events where is_production_day",
            float(len(production_events)),
            "fact_downtime_events",
            float(len(events)),
            0.0,
            "events",
            "Events outside the production window are retained and disclosed, "
            "not deleted.",
        ),
        _row(
            "hourly_source_match",
            "Hourly records present in both hourly sources vs all transformed hours",
            "source_coverage = Both",
            float((hourly["source_coverage"] == "Both").sum()),
            "fact_hourly_performance",
            float(len(hourly)),
            0.0,
            "hours",
            "Output-only and operations-only hours are retained with nulls.",
        ),
        _row(
            "daily_time_reconciliation",
            "Daily rows outside monitored = operating + downtime tolerance",
            "rows with absolute variance > 0.01h",
            float(
                (daily["time_reconciliation_variance_h"].abs() > 0.01).sum()
            ),
            "daily rows tested",
            float(len(daily)),
            0.0,
            "rows",
            "Row-level condition is listed in data_quality_report.csv; "
            "components are not adjusted.",
        ),
        _row(
            "date_dimension_coverage",
            "Date dimension rows vs continuous calendar span",
            "dim_date rows",
            float(len(dim_date)),
            "calendar days from min to max date",
            float(
                (
                    pd.to_datetime(dim_date["date"]).max()
                    - pd.to_datetime(dim_date["date"]).min()
                ).days
                + 1
            ),
            0.0,
            "days",
            "The dimension starts at the earliest event date and ends at the latest "
            "production date.",
        ),
    ]

    return pd.DataFrame(rows, columns=RECONCILIATION_COLUMNS)
