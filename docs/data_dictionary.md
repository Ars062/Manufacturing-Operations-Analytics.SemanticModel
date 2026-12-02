# Data dictionary

## Dim Date

Continuous calendar covering the source date range. `date_key` is an integer in `YYYYMMDD` form and is the primary key for all fact-table date relationships.

## Dim Product

| Column | Meaning |
|---|---|
| `product_key` | Stable analytical key such as `P03L` |
| `product_type_l` | Container capacity in litres |
| `product_name` | Human-readable product label |
| `volume_litres_per_unit` | Litres represented by one unit |

## Fact Daily Production

Grain: one row per production date and product size.

| Column | Meaning |
|---|---|
| `production_units` | Containers produced |
| `liters_produced` | Total volume; validated as units × container size |
| `production_start_ts`, `production_end_ts` | Production window |
| `published_efficiency` | Efficiency supplied by the dataset |
| `calculated_efficiency` | Operating hours ÷ monitored hours |
| `published_gallons_per_hour` | Source-published field retained without relabelling |
| `monitored_hours` | Total monitored interval |
| `operating_hours` | Effective runtime |
| `downtime_hours` | Paused/non-operating time reported by the source |
| `time_reconciliation_variance_h` | Monitored − operating − downtime |
| `litres_reconciliation_variance` | Published litres − units × product size |

## Fact Hourly Performance

Grain: one row per date and hour-start value after aggregation of duplicate operational records.

`source_coverage` identifies whether a date-hour key appeared in both source sheets, only the output sheet, or only the operations sheet. `operation_record_count` preserves evidence of aggregated raw observations.

## Fact Hourly Performance

Grain: one row per date and hour-start value after aggregation of duplicate operational records.

`source_coverage` identifies whether a date-hour key appeared in both source sheets, only the output sheet, or only the operations sheet. `operation_record_count` preserves evidence of aggregated raw observations.

## Fact Daily Line Performance

Grain: one row per production date. Aggregated from `Fact Daily Production` (date × product) to the production-day grain. `product_mix` lists the container sizes produced that day. Downtime-event metrics are scoped to production days only; events outside production coverage are disclosed separately rather than allocated.

| Column | Meaning |
|---|---|
| `date_key` | Integer date key in `YYYYMMDD` form; primary key |
| `date` | Production date |
| `production_day_index` | Sequential index of the production day within the source range |
| `product_count` | Number of distinct container sizes produced that day |
| `product_mix` | Container sizes produced, e.g. `3L + 5L` |
| `production_units` | Containers produced that day |
| `litres_produced` | Total filled volume that day |
| `monitored_hours`, `operating_hours`, `downtime_hours` | Daily monitored, operating and paused time |
| `operational_efficiency` | Operating hours ÷ monitored hours (weighted ratio) |
| `downtime_share` | Downtime hours ÷ monitored hours |
| `units_per_operating_hour` | Throughput during effective runtime |
| `downtime_events`, `event_downtime_minutes` | Event count and duration for production days |
| `long_stop_events`, `long_stop_minutes` | Events ≥ 15 minutes and their minutes |
| `long_stop_event_rate`, `long_stop_downtime_share` | Long-stop concentration by event count and by minutes |
| `events_per_operating_hour` | Stoppage frequency per effective runtime hour |
| `rolling_7_production_day_output` | Sum of output over the current and previous six production days |
| `rolling_7_production_day_efficiency` | Rolling weighted operational efficiency |
| `cumulative_production_units` | Cumulative output to date |
| `calendar_days_since_previous_production_day` | Gap in days between this and the previous production day |

## Fact Downtime Events

Grain: one downtime event.

Reported event duration is converted to minutes. A second duration is independently calculated from start and end timestamps, with the difference retained as `duration_variance_seconds`.

## Data Quality Report

Each row is an auditable validation rule. `REVIEW` does not automatically mean the data is wrong; it means an analyst should understand and document the condition before interpretation.

## Reconciliation Report

Grain: one reconciliation check. Compares independent source representations of the same quantity. Differences are retained and disclosed; they are never allocated or forced to zero. `PASS` means the quantities agree within the stated tolerance. `REVIEW` means an analyst must understand the source condition before using the affected KPI.

| Column | Meaning |
|---|---|
| `check_id` | Stable check identifier |
| `check_name` | Human-readable check name |
| `left_source` | First quantity and its source table |
| `left_value` | First quantity value |
| `right_source` | Second quantity and its source table |
| `right_value` | Second quantity value |
| `variance` | Left − right |
| `variance_pct` | Variance as a percentage of the right-hand quantity |
| `tolerance` | Acceptable absolute variance |
| `unit` | Unit of measure |
| `status` | `PASS` or `REVIEW` |
| `notes` | Explanation of the condition and any source limitation |

## KPI Catalogue

Grain: one KPI. Register of every measure considered for the project, whether the source supports it, and why. `Supported` KPIs are calculated from existing fields. `Not supported` KPIs cannot be calculated because the required fields do not exist; no values are fabricated for them.

| Column | Meaning |
|---|---|
| `kpi_id` | Stable KPI identifier |
| `category` | Production, Operational efficiency, Downtime, Quality, Cost or Data quality |
| `kpi_name` | Human-readable KPI name |
| `grain` | Analytical grain of the measure |
| `formula` | Calculation formula |
| `source_fields` | Source columns used |
| `support_status` | `Supported` or `Not supported` |
| `powerbi_measure` | Matching Power BI measure name, where one exists |
| `limitation` | Reason an unsupported KPI cannot be calculated |
