"""Pure KPI calculations for the manufacturing operations dataset.

The functions in this module keep the analytical definitions in one place so
that the ETL, SQL views, tests and Power BI measures can be reconciled against
the same formulas.  They do not create business data: every ratio is derived
from fields that exist in the source workbook.

Grain conventions
-----------------
* ``fact_daily_production``: one row per production date and product size.
* ``fact_daily_line_performance``: one row per production date.
* ``fact_downtime_events``: one row per stoppage event.

Weighted ratios (for example operational efficiency) must be calculated from
summed components, never by averaging row-level percentages.
"""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd


LONG_STOP_THRESHOLD_MINUTES = 15.0
ROLLING_WINDOW_PRODUCTION_DAYS = 7


def safe_divide(numerator: float, denominator: float) -> float:
    """Return numerator / denominator, or NaN when the denominator is zero."""
    if denominator is None or pd.isna(denominator) or denominator == 0:
        return float("nan")
    return float(numerator) / float(denominator)


def weighted_ratio(numerator: pd.Series, denominator: pd.Series) -> float:
    """Calculate a ratio from additive components (not an average of ratios)."""
    return safe_divide(numerator.sum(), denominator.sum())


def _ratio_series(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    return numerator.astype(float) / denominator.astype(float).replace(0, np.nan)


def long_stop_metrics(
    durations: Iterable[float],
    threshold: float = LONG_STOP_THRESHOLD_MINUTES,
) -> dict[str, float]:
    """Summarise event durations and the contribution of long stops.

    A long stop is an event whose reported duration is greater than or equal to
    ``threshold`` minutes.  The share is calculated from event minutes, which
    answers a different question from the long-stop event rate.
    """
    series = pd.Series(list(durations), dtype="float64").dropna()
    long_stops = series[series >= threshold]
    event_minutes = float(series.sum())
    long_stop_minutes = float(long_stops.sum())

    return {
        "event_count": int(len(series)),
        "event_minutes": event_minutes,
        "long_stop_events": int(len(long_stops)),
        "long_stop_minutes": long_stop_minutes,
        "long_stop_event_rate": safe_divide(len(long_stops), len(series)),
        "long_stop_downtime_share": safe_divide(long_stop_minutes, event_minutes),
        "mean_minutes": float(series.mean()) if len(series) else float("nan"),
        "median_minutes": float(series.median()) if len(series) else float("nan"),
        "p90_minutes": float(series.quantile(0.90)) if len(series) else float("nan"),
        "p95_minutes": float(series.quantile(0.95)) if len(series) else float("nan"),
        "max_minutes": float(series.max()) if len(series) else float("nan"),
    }


def build_daily_line_performance(
    daily: pd.DataFrame,
    events: pd.DataFrame,
) -> pd.DataFrame:
    """Aggregate the date × product fact to one row per production date.

    Event metrics are restricted to production days.  Events outside the
    production window remain in the event fact and are surfaced by the data
    quality and reconciliation outputs rather than being silently dropped.
    """
    required_daily = {
        "date",
        "product_type_l",
        "production_units",
        "liters_produced",
        "monitored_hours",
        "operating_hours",
        "downtime_hours",
        "production_start_ts",
        "production_end_ts",
    }
    missing = required_daily.difference(daily.columns)
    if missing:
        raise ValueError(f"Daily fact is missing required columns: {sorted(missing)}")

    base = daily.copy()
    base["date"] = pd.to_datetime(base["date"]).dt.normalize()

    line = (
        base.groupby("date", as_index=False)
        .agg(
            production_units=("production_units", "sum"),
            litres_produced=("liters_produced", "sum"),
            monitored_hours=("monitored_hours", "sum"),
            operating_hours=("operating_hours", "sum"),
            downtime_hours=("downtime_hours", "sum"),
            production_start_ts=("production_start_ts", "min"),
            production_end_ts=("production_end_ts", "max"),
            product_count=("product_type_l", "nunique"),
        )
        .sort_values("date")
        .reset_index(drop=True)
    )

    product_mix = (
        base.groupby("date")["product_type_l"]
        .apply(lambda values: " + ".join(f"{int(value)}L" for value in sorted(values.unique())))
        .rename("product_mix")
        .reset_index()
    )
    line = line.merge(product_mix, on="date", how="left", validate="one_to_one")

    line["date_key"] = line["date"].dt.strftime("%Y%m%d").astype("int64")
    line["production_day_index"] = np.arange(1, len(line) + 1, dtype="int64")
    line["operational_efficiency"] = _ratio_series(
        line["operating_hours"], line["monitored_hours"]
    )
    line["downtime_share"] = _ratio_series(
        line["downtime_hours"], line["monitored_hours"]
    )
    line["units_per_operating_hour"] = _ratio_series(
        line["production_units"], line["operating_hours"]
    )
    line["calendar_days_since_previous_production_day"] = (
        line["date"].diff().dt.days.astype("float64")
    )

    event_frame = events.copy()
    event_frame["date"] = pd.to_datetime(event_frame["date"]).dt.normalize()
    if "is_production_day" in event_frame.columns:
        event_frame = event_frame[event_frame["is_production_day"].astype(bool)]
    else:
        event_frame = event_frame[event_frame["date"].isin(set(line["date"]))]

    event_agg = (
        event_frame.groupby("date", as_index=False)
        .agg(
            downtime_events=("downtime_id", "nunique"),
            event_downtime_minutes=("reported_duration_minutes", "sum"),
        )
    )
    long_stop_agg = (
        event_frame[
            event_frame["reported_duration_minutes"] >= LONG_STOP_THRESHOLD_MINUTES
        ]
        .groupby("date", as_index=False)
        .agg(
            long_stop_events=("downtime_id", "nunique"),
            long_stop_minutes=("reported_duration_minutes", "sum"),
        )
    )
    line = line.merge(event_agg, on="date", how="left", validate="one_to_one")
    line = line.merge(long_stop_agg, on="date", how="left", validate="one_to_one")

    for column in (
        "downtime_events",
        "event_downtime_minutes",
        "long_stop_events",
        "long_stop_minutes",
    ):
        line[column] = line[column].fillna(0)

    line["downtime_events"] = line["downtime_events"].astype("int64")
    line["long_stop_events"] = line["long_stop_events"].astype("int64")
    line["events_per_operating_hour"] = _ratio_series(
        line["downtime_events"], line["operating_hours"]
    )
    line["long_stop_event_rate"] = _ratio_series(
        line["long_stop_events"], line["downtime_events"]
    )
    line["long_stop_downtime_share"] = _ratio_series(
        line["long_stop_minutes"], line["event_downtime_minutes"]
    )
    line["event_minutes_to_daily_downtime_ratio"] = _ratio_series(
        line["event_downtime_minutes"], line["downtime_hours"] * 60
    )

    line["rolling_7_production_day_output"] = (
        line["production_units"].rolling(ROLLING_WINDOW_PRODUCTION_DAYS, min_periods=1).sum()
    ).astype("int64")
    rolling_operating = line["operating_hours"].rolling(
        ROLLING_WINDOW_PRODUCTION_DAYS, min_periods=1
    ).sum()
    rolling_monitored = line["monitored_hours"].rolling(
        ROLLING_WINDOW_PRODUCTION_DAYS, min_periods=1
    ).sum()
    line["rolling_7_production_day_efficiency"] = _ratio_series(
        rolling_operating, rolling_monitored
    )
    line["cumulative_production_units"] = line["production_units"].cumsum().astype("int64")

    columns = [
        "date_key",
        "date",
        "production_day_index",
        "product_count",
        "product_mix",
        "production_units",
        "litres_produced",
        "monitored_hours",
        "operating_hours",
        "downtime_hours",
        "operational_efficiency",
        "downtime_share",
        "units_per_operating_hour",
        "production_start_ts",
        "production_end_ts",
        "downtime_events",
        "event_downtime_minutes",
        "long_stop_events",
        "long_stop_minutes",
        "events_per_operating_hour",
        "long_stop_event_rate",
        "long_stop_downtime_share",
        "event_minutes_to_daily_downtime_ratio",
        "rolling_7_production_day_output",
        "rolling_7_production_day_efficiency",
        "cumulative_production_units",
        "calendar_days_since_previous_production_day",
    ]
    return line[columns]


def build_monthly_performance(line_daily: pd.DataFrame) -> pd.DataFrame:
    """Build the monthly operational summary from the daily line fact."""
    frame = line_daily.copy()
    frame["year_month"] = pd.to_datetime(frame["date"]).dt.strftime("%Y-%m")

    monthly = (
        frame.groupby("year_month", as_index=False)
        .agg(
            production_days=("date", "nunique"),
            production_units=("production_units", "sum"),
            litres_produced=("litres_produced", "sum"),
            monitored_hours=("monitored_hours", "sum"),
            operating_hours=("operating_hours", "sum"),
            downtime_hours=("downtime_hours", "sum"),
            downtime_events=("downtime_events", "sum"),
            event_downtime_minutes=("event_downtime_minutes", "sum"),
            long_stop_events=("long_stop_events", "sum"),
            long_stop_minutes=("long_stop_minutes", "sum"),
        )
        .sort_values("year_month")
        .reset_index(drop=True)
    )

    monthly["operational_efficiency"] = _ratio_series(
        monthly["operating_hours"], monthly["monitored_hours"]
    )
    monthly["units_per_operating_hour"] = _ratio_series(
        monthly["production_units"], monthly["operating_hours"]
    )
    monthly["average_daily_output"] = _ratio_series(
        monthly["production_units"], monthly["production_days"]
    )
    monthly["downtime_share"] = _ratio_series(
        monthly["downtime_hours"], monthly["monitored_hours"]
    )
    monthly["events_per_production_day"] = _ratio_series(
        monthly["downtime_events"], monthly["production_days"]
    )
    monthly["events_per_operating_hour"] = _ratio_series(
        monthly["downtime_events"], monthly["operating_hours"]
    )
    monthly["event_minutes_per_production_day"] = _ratio_series(
        monthly["event_downtime_minutes"], monthly["production_days"]
    )
    monthly["long_stop_event_rate"] = _ratio_series(
        monthly["long_stop_events"], monthly["downtime_events"]
    )
    monthly["long_stop_downtime_share"] = _ratio_series(
        monthly["long_stop_minutes"], monthly["event_downtime_minutes"]
    )

    return monthly[
        [
            "year_month",
            "production_days",
            "production_units",
            "litres_produced",
            "monitored_hours",
            "operating_hours",
            "downtime_hours",
            "operational_efficiency",
            "units_per_operating_hour",
            "average_daily_output",
            "downtime_share",
            "downtime_events",
            "event_downtime_minutes",
            "event_minutes_per_production_day",
            "long_stop_events",
            "long_stop_minutes",
            "long_stop_event_rate",
            "long_stop_downtime_share",
            "events_per_production_day",
            "events_per_operating_hour",
        ]
    ]


def build_kpi_catalogue() -> pd.DataFrame:
    """Return the KPI support matrix.

    This is metadata, not production data.  It records which measures the source
    can support and which common manufacturing KPIs cannot be calculated from
    the available fields.
    """
    supported = [
        (
            "total_production_units",
            "Production",
            "Total production units",
            "Production day × product",
            "SUM(production_units)",
            "daily_operation_summary.production_units",
            "Total Production Units",
            "Additive across products and dates.",
        ),
        (
            "total_litres_produced",
            "Production",
            "Total litres produced",
            "Production day × product",
            "SUM(liters_produced)",
            "daily_operation_summary.liters_produced",
            "Total Litres Produced",
            "Validated against units × container size.",
        ),
        (
            "production_days",
            "Production",
            "Production days",
            "Production day",
            "COUNT(DISTINCT date_key)",
            "daily_operation_summary.date",
            "Production Days",
            "Distinct dates with production, not calendar days.",
        ),
        (
            "average_daily_output",
            "Production",
            "Average output per production day",
            "Production day",
            "Total production units ÷ production days",
            "production_units, date",
            "Average Daily Output",
            "Denominator is production days, not calendar days.",
        ),
        (
            "units_per_operating_hour",
            "Production",
            "Throughput per operating hour",
            "Production day",
            "Production units ÷ operating hours",
            "production_units, operating_hours",
            "Units per Operating Hour",
            "Runtime throughput, not capacity or rated speed.",
        ),
        (
            "rolling_7_production_day_output",
            "Production",
            "Rolling 7-production-day output",
            "Production day",
            "Sum of output over the current and previous six production days",
            "production_units, date",
            "",
            "Exposed as a daily line-table column; do not sum the rolling column across dates.",
        ),
        (
            "operational_efficiency",
            "Operational efficiency",
            "Operational efficiency",
            "Production day",
            "Operating hours ÷ monitored hours",
            "operating_hours, monitored_hours",
            "Operational Efficiency",
            "Weighted ratio of additive hours. Not OEE or availability.",
        ),
        (
            "downtime_hours",
            "Operational efficiency",
            "Downtime hours",
            "Production day",
            "SUM(downtime_hours)",
            "daily_operation_summary.pause_time_dec",
            "Downtime Hours",
            "Source-reported paused time, not a reason-coded loss category.",
        ),
        (
            "downtime_share",
            "Operational efficiency",
            "Downtime share of monitored time",
            "Production day",
            "Downtime hours ÷ monitored hours",
            "downtime_hours, monitored_hours",
            "Downtime Share",
            "Descriptive time share; not availability.",
        ),
        (
            "downtime_events",
            "Downtime",
            "Downtime events",
            "Event",
            "COUNT(DISTINCT downtime_id)",
            "downtime_event_log.downtime_id",
            "Downtime Events",
            "Source event log; production-day scope is available separately.",
        ),
        (
            "event_downtime_minutes",
            "Downtime",
            "Event-recorded downtime",
            "Event",
            "SUM(reported_duration_minutes)",
            "downtime_event_log.downtime_time",
            "Event Downtime Minutes",
            "Event-log duration; may not equal daily paused time.",
        ),
        (
            "average_event_duration",
            "Downtime",
            "Average event duration",
            "Event",
            "AVERAGE(reported_duration_minutes)",
            "reported_duration_minutes",
            "Average Event Duration Minutes",
            "Sensitive to long stops; report median and P90 alongside it.",
        ),
        (
            "median_event_duration",
            "Downtime",
            "Median event duration",
            "Event",
            "MEDIAN(reported_duration_minutes)",
            "reported_duration_minutes",
            "Median Event Duration Minutes",
            "Robust central tendency for a right-skewed event distribution.",
        ),
        (
            "p90_event_duration",
            "Downtime",
            "90th percentile event duration",
            "Event",
            "PERCENTILE.INC(reported_duration_minutes, 0.90)",
            "reported_duration_minutes",
            "P90 Event Duration Minutes",
            "Tail indicator; not a target or service level.",
        ),
        (
            "long_stop_event_rate",
            "Downtime",
            "Long-stop event rate (15+ minutes)",
            "Event",
            "Events ≥ 15 minutes ÷ all events",
            "reported_duration_minutes",
            "Long Stop Event Rate",
            "Event-count concentration; pair with long-stop downtime share.",
        ),
        (
            "long_stop_downtime_share",
            "Downtime",
            "Long-stop share of event downtime",
            "Event",
            "Minutes from events ≥ 15 minutes ÷ all event minutes",
            "reported_duration_minutes",
            "Long Stop Downtime Share",
            "Time-weighted concentration; differs from the event rate.",
        ),
        (
            "stoppage_frequency",
            "Downtime",
            "Stoppage frequency per operating hour",
            "Production day",
            "Downtime events ÷ operating hours",
            "downtime_events, operating_hours",
            "Stoppage Frequency per Operating Hour",
            "Descriptive frequency, not MTBF or reliability engineering.",
        ),
        (
            "events_per_production_day",
            "Downtime",
            "Downtime events per production day",
            "Production day",
            "Downtime events ÷ production days",
            "downtime_events, date",
            "Downtime Events per Production Day",
            "Event count normalized by production days.",
        ),
        (
            "production_day_event_coverage",
            "Data quality",
            "Production-day event coverage",
            "Dataset",
            "Events on production days ÷ all events",
            "is_production_day",
            "Production-Day Event Coverage",
            "Events outside the production window are retained and disclosed.",
        ),
        (
            "hourly_source_match_rate",
            "Data quality",
            "Hourly source match rate",
            "Hour",
            "Hour keys present in both hourly sources ÷ all transformed hours",
            "source_coverage",
            "Hourly Source Match Rate",
            "Measures completeness of the two hourly inputs.",
        ),
        (
            "hourly_output_reconciliation_gap",
            "Data quality",
            "Daily vs hourly output gap",
            "Dataset",
            "Daily production units − hourly reported units",
            "production_units, production_units_reported",
            "Hourly Output Reconciliation Gap",
            "Unexplained source gap is retained, not allocated.",
        ),
        (
            "daily_downtime_reconciliation_gap",
            "Data quality",
            "Daily vs event downtime gap",
            "Dataset",
            "Daily downtime minutes − production-day event minutes",
            "downtime_hours, reported_duration_minutes",
            "Daily Downtime Reconciliation Gap",
            "Unexplained timing/scope difference is retained, not forced to zero.",
        ),
    ]

    unsupported = [
        (
            "production_target_attainment",
            "Production",
            "Production target attainment / actual vs plan",
            "No target, plan or schedule fields",
            "Not supported: the source contains actual output only.",
        ),
        (
            "capacity_utilisation",
            "Operational efficiency",
            "Capacity utilisation",
            "No available time, scheduled capacity or rated speed",
            "Not supported: monitored time is not scheduled capacity.",
        ),
        (
            "oee",
            "Operational efficiency",
            "Overall Equipment Effectiveness (OEE)",
            "No availability, performance (ideal cycle) or quality components",
            "Not supported: the three OEE components cannot be established.",
        ),
        (
            "availability_rate",
            "Operational efficiency",
            "Availability",
            "No scheduled production time or planned/unplanned downtime split",
            "Not supported: operating ÷ monitored is reported as operational efficiency only.",
        ),
        (
            "performance_rate",
            "Operational efficiency",
            "Performance rate",
            "No ideal cycle time or rated speed",
            "Not supported: throughput is reported, but not against a rated standard.",
        ),
        (
            "quality_rate_yield",
            "Quality",
            "Quality rate / yield",
            "No good/reject counts or input-output mass balance",
            "Not supported: the source has no quality outcome field.",
        ),
        (
            "defect_rate",
            "Quality",
            "Defect rate",
            "No inspection, defect or rejection records",
            "Not supported: defect rates would require fabricated data.",
        ),
        (
            "rejection_trend",
            "Quality",
            "Rejection trend",
            "No reject counts by date or product",
            "Not supported: no rejection field exists.",
        ),
        (
            "scrap_waste",
            "Quality",
            "Scrap / waste",
            "No waste, scrap or rework quantities",
            "Not supported: no waste or scrap measurement exists.",
        ),
        (
            "production_cost",
            "Cost",
            "Production cost",
            "No cost, price, invoice or ledger fields",
            "Not supported: no cost data exists in the source.",
        ),
        (
            "cost_per_unit",
            "Cost",
            "Cost per unit",
            "No cost numerator",
            "Not supported: unit costs would be invented.",
        ),
        (
            "material_cost_variance",
            "Cost",
            "Material cost variance",
            "No standard or actual material cost",
            "Not supported: no material cost or variance data exists.",
        ),
        (
            "labour_productivity",
            "Cost",
            "Labour productivity",
            "No labour hours, headcount or shift roster",
            "Not supported: labour input is absent.",
        ),
        (
            "energy_consumption",
            "Cost",
            "Energy / resource consumption",
            "No energy, water or utility meter data",
            "Not supported: no resource-consumption fields exist.",
        ),
        (
            "changeover_time",
            "Operational efficiency",
            "Changeover time",
            "No changeover, setup or product-run classification",
            "Not supported: pauses are not classified by cause.",
        ),
    ]

    columns = [
        "kpi_id",
        "category",
        "kpi_name",
        "grain",
        "formula",
        "source_fields",
        "support_status",
        "powerbi_measure",
        "limitation",
    ]
    rows = [
        (
            row[0],
            row[1],
            row[2],
            row[3],
            row[4],
            row[5],
            "Supported",
            row[6],
            row[7],
        )
        for row in supported
    ]
    rows += [
        (
            kpi_id,
            category,
            name,
            "Not applicable",
            "Not calculated",
            requirement,
            "Not supported",
            "",
            limitation,
        )
        for kpi_id, category, name, requirement, limitation in unsupported
    ]
    return pd.DataFrame(rows, columns=columns)
