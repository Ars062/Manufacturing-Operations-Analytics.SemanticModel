# KPI definitions, formulas and assumptions

This document defines every KPI considered for the Manufacturing Operations & Production Performance Analytics project, the fields it uses, whether the source dataset supports it, and the assumptions and limitations that apply.

## Supported KPIs

These KPIs are calculated from fields that exist in the source workbook. No business data is fabricated.

### Production

| KPI | Formula | Source fields | Assumptions / limitations |
|---|---|---|---|
| Total Production Units | SUM(production_units) | `daily_operation_summary.production_units` | Additive across products and dates. |
| Total Litres Produced | SUM(liters_produced) | `daily_operation_summary.liters_produced` | Validated against units × container size (litres reconciliation passes). |
| Production Days | COUNT(DISTINCT date_key) | `daily_operation_summary.date` | Distinct dates with production, not calendar days in the range. |
| Average Daily Output | Total production units ÷ production days | `production_units`, `date` | Denominator is production days, not calendar days. |
| Units per Operating Hour | Production units ÷ operating hours | `production_units`, `operating_hours` | Runtime throughput, not capacity or rated speed. |
| Rolling 7-Production-Day Output | Sum of output over current + previous six production days | `production_units`, `date` | Day-grain column; do not sum the rolling column across dates. |
| Cumulative Production Units | Cumulative sum of production units ordered by date | `production_units`, `date` | Historical running total; resets per source range. |

### Operational efficiency

| KPI | Formula | Source fields | Assumptions / limitations |
|---|---|---|---|
| Operational Efficiency | Operating hours ÷ monitored hours | `operating_hours`, `monitored_hours` | Weighted ratio of additive components. **Not** an average of row-level percentages. **Not** OEE or availability. |
| Downtime Hours | SUM(downtime_hours) | `daily_operation_summary.pause_time_dec` | Source-reported paused time, not a reason-coded loss category. |
| Downtime Share | Downtime hours ÷ monitored hours | `downtime_hours`, `monitored_hours` | Descriptive time share; not availability. |

### Downtime

| KPI | Formula | Source fields | Assumptions / limitations |
|---|---|---|---|
| Downtime Events | COUNT(DISTINCT downtime_id) | `downtime_event_log.downtime_id` | Source event log; production-day scope available separately. |
| Event Downtime Minutes | SUM(reported_duration_minutes) | `downtime_event_log.downtime_time` | Event-log duration; may not equal daily paused time. |
| Average Event Duration | AVERAGE(reported_duration_minutes) | `reported_duration_minutes` | Sensitive to long stops; report median and P90 alongside it. |
| Median Event Duration | MEDIAN(reported_duration_minutes) | `reported_duration_minutes` | Robust central tendency for a right-skewed event distribution. |
| P90 Event Duration | PERCENTILE(reported_duration_minutes, 0.90) | `reported_duration_minutes` | Tail indicator; not a target or service level. |
| Long Stop Events | COUNT events ≥ 15 minutes | `reported_duration_minutes` | Threshold of 15 minutes is analytical, not a source-defined standard. |
| Long Stop Event Rate | Long-stop events ÷ all events | `reported_duration_minutes` | Event-count concentration; pair with long-stop downtime share. |
| Long Stop Downtime Share | Long-stop minutes ÷ all event minutes | `reported_duration_minutes` | Time-weighted concentration; differs from the event rate. |
| Stoppage Frequency per Operating Hour | Downtime events ÷ operating hours | `downtime_events`, `operating_hours` | Descriptive frequency, not MTBF or reliability engineering. |
| Downtime Events per Production Day | Downtime events ÷ production days | `downtime_events`, `date` | Event count normalised by production days. |
| Production-Day Event Coverage | Events on production days ÷ all events | `is_production_day` | Events outside production coverage are retained and disclosed. |

### Data quality

| KPI | Formula | Source fields | Assumptions / limitations |
|---|---|---|---|
| Hourly Source Match Rate | Hour keys in both hourly sources ÷ all transformed hours | `source_coverage` | Measures completeness of the two hourly inputs. |
| Hourly Output Reconciliation Gap | Daily units − hourly reported units | `production_units`, `production_units_reported` | Unexplained source gap is retained, not allocated. |
| Daily Downtime Reconciliation Gap | Daily downtime minutes − production-day event minutes | `downtime_hours`, `reported_duration_minutes` | Unexplained timing/scope difference is retained, not forced to zero. |

## Unsupported KPIs

These KPIs cannot be calculated because the required fields do not exist in the source dataset. They are recorded as `Not supported` in `data/processed/kpi_catalogue.csv`, and no values are fabricated for them.

| KPI | Reason not supported |
|---|---|
| Production target attainment / actual vs planned | No target, plan or schedule fields exist. |
| Capacity utilisation | No scheduled capacity or rated speed exists. |
| Overall Equipment Effectiveness (OEE) | No availability, ideal-cycle or quality components exist. |
| Availability rate | No scheduled production time or planned/unplanned downtime split exists. |
| Performance rate | No ideal cycle time or rated speed exists. |
| Quality rate / yield | No good/reject counts or input-output mass balance exists. |
| Defect rate | No inspection, defect or rejection records exist. |
| Rejection trend | No reject counts by date or product exist. |
| Scrap / waste | No waste, scrap or rework quantities exist. |
| Production cost | No cost, price, invoice or ledger fields exist. |
| Cost per unit | No cost numerator exists. |
| Material cost variance | No standard or actual material cost exists. |
| Labour productivity | No labour hours, headcount or shift roster exists. |
| Energy / resource consumption | No energy, water or utility meter data exists. |
| Changeover time | No changeover, setup or product-run classification exists. |

## Ratio convention

All weighted ratios (for example operational efficiency and downtime share) are calculated from summed additive components:

ratio = SUM(numerator) / SUM(denominator)

They are never calculated as the average of row-level percentages. Where a denominator is zero, the ratio is null (blank), not zero.

## Data transformations

All transformations are documented in the ETL (`src/etl.py`) and the data dictionary. The raw source workbook (`data/raw/production_raw.xlsx`) is preserved unchanged and its MD5 is verified before every run (`d9c095d5eba8706ac7dda92af63f5c35`).
