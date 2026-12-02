# Data reconciliation checks

This document defines the auditable numeric reconciliation checks produced by `src/reconciliation.py` and written to `data/processed/reconciliation_report.csv`. Each check compares independent source representations of the same quantity. Differences are retained and disclosed; they are never allocated or forced to zero.

## Check convention

- `PASS` — the two quantities agree within the stated tolerance.
- `REVIEW` — an analyst must understand and document the source condition before using the affected KPI.
- `variance = left − right`; `variance_pct = variance / right` (null when right is zero).

## Reconciliation checks

| Check | Left source | Right source | Tolerance | Unit | What a REVIEW result means |
|---|---|---|---|---|---|
| Daily production units vs hourly reported output | `fact_daily_production` | `fact_hourly_performance` | 0 | units | The two hourly source sheets do not fully reconcile. Output-only hours remain visible through `source_coverage`; no output is allocated. |
| Daily paused time vs production-day event duration | `fact_daily_production` (downtime_hours × 60) | `fact_downtime_events` (production days only) | 0 | minutes | Event timing and daily pause accounting do not fully reconcile. Events outside production coverage are excluded from this comparison. |
| Published litres vs units × container size | `fact_daily_production.liters_produced` | `production_units × product_type_l` | 0.001 | litres | Exact source-level identity; zero variance is expected. |
| Reported event duration vs timestamp-derived duration | `reported_duration_minutes` | `calculated_duration_minutes` | 0.01 | minutes | Independent duration calculation; zero variance is expected. |
| Monthly summary units vs daily fact units | `monthly_summary` | `fact_daily_production` | 0 | units | Derived-table reconciliation; must preserve output. |
| Daily line fact units vs date × product fact units | `fact_daily_line_performance` | `fact_daily_production` | 0 | units | Aggregation from date × product to date grain must preserve output. |
| Events on production days vs all source events | `fact_downtime_events` where `is_production_day` | `fact_downtime_events` | 0 | events | Events outside the production window are retained and disclosed, not deleted. |
| Hourly source match | `source_coverage = Both` | All transformed hours | 0 | hours | Output-only and operations-only hours are retained with nulls. |
| Daily time reconciliation | Rows with \|variance\| > 0.01 h | Daily rows tested | 0 | rows | Row-level condition is listed in `data_quality_report.csv`; components are not adjusted. |
| Date dimension coverage | `dim_date` rows | Calendar days from min to max date | 0 | days | Dimension starts at the earliest event date and ends at the latest production date. |

## Current results

Running `python src/etl.py` against the archived source produces:

- 10 reconciliation checks
- 5 PASS, 5 REVIEW
- Daily vs hourly output gap: 196 units (0.32% of daily output)
- Daily vs event downtime gap: ~395 minutes (4.8% of daily downtime)

The two REVIEW gaps are descriptive source conditions, not errors introduced by the ETL. They are disclosed on the Power BI Data Quality & Governance page and in the reconciliation report rather than corrected silently.

## Reproducing the checks

```bash
python src/etl.py
python -m unittest discover -s tests -v
```

The ETL regenerates `reconciliation_report.csv`; `tests/test_reconciliation.py` locks the check structure, column set, PASS/REVIEW statuses and the known gap values.
