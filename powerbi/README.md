# Power BI report

The repository contains an editable Power BI Project (`.pbip`) with a TMDL semantic model and four PBIR report pages:

1. Executive Overview
2. Production Performance
3. Downtime Analysis
4. Data Quality & Governance

Open `ManufacturingOperationsAnalytics/Manufacturing Operations Analytics.pbip` in Power BI Desktop. The model imports the versioned CSV outputs from this repository's public GitHub URLs, so another reviewer can refresh it without recreating local paths.

## Headline reconciliation

The report measures and `tests/test_powerbi_reconciliation.py` reconcile the cards to the figures published in the project README:

| Metric | Expected report value | Calculation |
|---|---:|---|
| Production units | 60,888 | Sum of daily production units |
| Litres produced | 212,358 | Sum of daily litres |
| Operational efficiency | 42.6595% | Operating hours / monitored hours |
| Downtime hours | 137.564 | Sum of daily downtime hours |
| Units per operating hour | 598.061 | Production units / operating hours |
| Downtime events | 1,388 | Distinct downtime IDs |
| Event downtime | 7,914.032 minutes | Sum of event durations |
| Average event duration | 5.702 minutes | Average of event durations |
| Median event duration | 1.501 minutes | Median of event durations |
| Long stop events | 65 | Events ≥ 15 minutes |
| Long stop event rate | 4.68% | Long stop events / all events |
| Long stop downtime share | 61.87% | Long stop minutes / all event minutes |
| Daily / hourly rows | 59 / 275 | Validated fact-table row counts |
| Line days | 56 | Date-grain production line table |
| Reconciliation checks | 10 (5 PASS, 5 REVIEW) | Auditable numeric checks |

Operational Efficiency is a weighted ratio. It is not an average of row-level percentages and must not be labelled OEE.

### New measures added

| Measure | DAX pattern | Format | Purpose |
|---|---|---|---|
| Events per Operating Hour | DIVIDE([Downtime Events], [Operating Hours]) | #,##0.0 | Stoppage frequency per runtime hour |
| Downtime Events per Production Day | DIVIDE([Downtime Events], [Production Days]) | #,##0.0 | Event count normalised by production days |
| Long Stop Minutes | CALCULATE([Event Downtime Minutes], duration ≥ 15) | #,##0.0 | Minutes from long stops |
| Long Stop Downtime Share | DIVIDE([Long Stop Minutes], [Event Downtime Minutes]) | 0.0% | Time-weighted long-stop concentration |
| Downtime Events on Production Days | CALCULATE([Downtime Events], is_production_day = TRUE) | #,##0 | Event count scoped to production days |
| Hourly Output Reconciliation Gap | [Total Production Units] − [Hourly Reported Output] | #,##0 | Disclosed output gap |
| Daily Downtime Reconciliation Gap Minutes | [Downtime Hours] × 60 − [Event Downtime Minutes] | #,##0.0 | Disclosed downtime gap |

### New model tables

| File | Power BI table | Role |
|---|---|---|
| `fact_daily_line_performance.csv` | Fact Daily Line Performance | Date-grain production line table (relationship to Dim Date) |
| `monthly_summary.csv` | Monthly Summary | Monthly operational summary |
| `reconciliation_report.csv` | Reconciliation Report | Auditable numeric checks (no relationships) |
| `kpi_catalogue.csv` | KPI Catalogue | Supported / unsupported KPI register (no relationships) |

Operational Efficiency remains a weighted ratio of operating to monitored hours. Do not average the row-level efficiency percentages.

## Filters and interactions

- Executive Overview: Date and Product dropdown slicers filter the KPI card, monthly trends, product chart and production-day table.
- Production Performance: Date and Product dropdown slicers filter the matrix, hourly trend, heatmap, scatter plot and decomposition tree.
- Downtime Analysis: Date and Duration Band dropdown slicers filter all event cards, charts, heatmap and event detail.
- Data Quality & Governance: the validation table is deliberately isolated from cross-filtering. This prevents selecting a quality check from changing operational totals.
- Cross-filtering remains enabled between operational charts unless an interaction is explicitly disabled above.
- Slicers are page-local so each analytical question can be reset independently.

## Refresh steps

1. Run `python src/etl.py` and `python -m unittest discover -s tests -v`.
2. Commit the regenerated files under `data/processed/` if the source changes.
3. Open the `.pbip` project in Power BI Desktop.
4. Select **Home → Refresh**. For the GitHub raw URLs, choose an Anonymous Web credential at the repository root level if prompted.
5. Confirm the headline figures against the table above and review the Data Quality & Governance page before publishing.
6. Save the project. Use **File → Save As** for a `.pbix`, or export a `.pbit` template if a binary/template artefact is required.