# Manufacturing Operations & Production Performance Analytics

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/tests-34%20passing-blue)](LICENSE)
[![License: MIT](https://img.shields.io/badge/Code-MIT-2BAE9B.svg)](LICENSE)

An end-to-end manufacturing analytics project adapted from **[manufacturing-operations-analytics](https://github.com/agbajames/manufacturing-operations-analytics)** by James Agba. This fork extends the original implementation with production-performance KPIs, data-engineering validation, reconciliation checks, KPI definitions, and Power BI model improvements — all while preserving the original dataset, MIT licence, and CC BY 4.0 dataset attribution.

---

## What changed in this adaptation

The original repository provided a working star-schema ETL, four-page Power BI report, tests, and documentation. This adaptation keeps that architecture intact and adds:

### New source files
| File | Purpose |
|------|---------|
| `src/kpis.py` | Pure Python/Pandas KPI calculations: operational efficiency, downtime share, long-stop metrics, rolling output, throughput per operating hour, event frequency, and more. No unsupported KPIs are fabricated. |
| `src/reconciliation.py` | Auditable numeric reconciliation checks comparing independent source representations of the same quantity (daily vs hourly output, daily vs event downtime, litres vs units, etc.). Differences are disclosed, never allocated or forced to zero. |

### New tests
| File | Purpose |
|------|---------|
| `tests/test_kpis.py` | 9 tests locking KPI calculation definitions (weighted ratios, long-stop metrics, daily line aggregation, monthly aggregates, KPI catalogue classification). |
| `tests/test_reconciliation.py` | 6 tests locking reconciliation report structure, PASS/REVIEW statuses, and known gap values (196-unit output gap, ~395-minute downtime gap). |
| `tests/test_sql_views.py` | 7 tests validating SQLite tables, views, and aggregates produced by the ETL. |

### New processed data outputs
| File | Purpose |
|------|---------|
| `data/processed/fact_daily_line_performance.csv` | Date-grain production line table (56 rows): daily output, efficiency, downtime share, rolling 7-production-day output, cumulative output, long-stop metrics per day. |
| `data/processed/reconciliation_report.csv` | 10 auditable numeric reconciliation checks (5 PASS, 5 REVIEW). |
| `data/processed/kpi_catalogue.csv` | 37 KPI register: 22 supported, 15 unsupported (with reasons). |

### New documentation
| File | Purpose |
|------|---------|
| `docs/kpi_definitions.md` | Full KPI definitions, formulas, assumptions, and limitations for every supported and unsupported KPI. |
| `docs/reconciliation.md` | Definitions of all 10 reconciliation checks, their tolerances, and current results. |

### Modified files
| File | Change |
|------|--------|
| `src/etl.py` | Builds `fact_daily_line_performance`, `reconciliation_report`, `kpi_catalogue`; scopes downtime events to production days; adds `is_production_day` and `event_scope` to the event fact; creates SQLite views; writes analysis summary with capability flags (targets/OEE/quality/cost not supported). |
| `powerbi/measures.dax` | Adds 8 new measures: Events per Operating Hour, Downtime Events per Production Day, Long Stop Minutes, Long Stop Downtime Share, Downtime Events on Production Days, Hourly Output Reconciliation Gap, Daily Downtime Reconciliation Gap Minutes. |
| `scripts/build_powerbi_project.mjs` | Adds new TMDL tables (Fact Daily Line Performance, Monthly Summary, Reconciliation Report, KPI Catalogue), new measures, new relationships, and switches data source from `Web.Contents` (GitHub raw URLs) to `File.Contents` (local CSVs) so the report opens correctly in Power BI Desktop. |
| `powerbi/README.md`, `powerbi/model-and-build-guide.md` | Updated with new tables, measures, and relationships. |
| `sql/postgres_schema.sql`, `sql/load_postgres.sql` | Adds `fact_daily_line_performance`, `reconciliation_report`, `kpi_catalogue` tables and `vw_daily_line_performance`, `vw_kpi_support`, `vw_reconciliation_summary` views. |
| `docs/data_dictionary.md`, `docs/data_limitations.md` | Documents new tables and adds limitations about unsupported KPIs (targets, OEE, defects, costs, labour, etc.). |
| `README.md` | This file: rewritten to document our changes, supported vs unsupported KPIs, and how to reproduce. |
| `LICENSE-DATA.md` | Retains original CC BY 4.0 attribution and adds a modifications disclosure section as required by CC BY 4.0 §3(a). |

---

## What we deliberately did NOT do (no fabricated data)

The source dataset does **not** contain the following fields, so we did **not** calculate or fabricate these KPIs:

- **Production targets / actual vs planned** — no target, plan, or schedule fields exist
- **Capacity utilisation** — no scheduled capacity or rated speed exists
- **OEE (Overall Equipment Effectiveness)** — no availability, ideal-cycle, or quality components exist
- **Defect rate / rejection trend / yield / scrap** — no quality outcome fields exist
- **Production cost / cost per unit / material cost variance** — no cost or ledger fields exist
- **Labour productivity** — no labour hours or headcount fields exist
- **Energy / resource consumption** — no meter data exists

All 15 unsupported KPIs are documented in `data/processed/kpi_catalogue.csv` and `docs/kpi_definitions.md` with their reasons.

---

## Supported KPIs (calculated from existing fields)

| Category | KPIs |
|----------|------|
| Production | Total production units, total litres produced, production days, average daily output, units per operating hour, rolling 7-production-day output, cumulative production units |
| Operational efficiency | Operational efficiency (weighted), downtime hours, downtime share |
| Downtime | Downtime events, event downtime minutes, average/median/P90 event duration, long-stop events, long-stop event rate, long-stop downtime share, stoppage frequency per operating hour, downtime events per production day |
| Data quality | Hourly source match rate, hourly output reconciliation gap, daily downtime reconciliation gap, production-day event coverage |

---

## Actual results (from the source dataset)

- **Coverage:** 56 production days, 22 Jul 2022 – 10 Feb 2023
- **Production units:** 60,888 containers; **litres produced:** 212,358
- **Weighted operational efficiency:** 42.66% (operating ÷ monitored hours)
- **Downtime hours:** 137.564 (57.6% of monitored time)
- **Downtime events:** 1,388 (median duration 1.5 min; P90 6.5 min)
- **Long stops (≥15 min):** 65 events (4.68% of events) = 61.87% of event-recorded downtime minutes
- **Reconciliation:** 5 PASS, 5 REVIEW — output gap 196 units (0.32%), downtime gap ~395 minutes (4.8%), both disclosed, not allocated

---

## Repository structure

```
manufacturing-operations-analytics/
  .github/
    workflows/
  assets/
    diagrams/
    powerbi/
    workbook_preview.png
  data/
    raw/
      production_raw.xlsx          # Original source (preserved, MD5 verified)
    processed/
      fact_daily_line_performance.csv   # New
      reconciliation_report.csv         # New
      kpi_catalogue.csv                 # New
      dim_date.csv
      dim_product.csv
      fact_daily_production.csv
      fact_hourly_performance.csv
      fact_downtime_events.csv
      monthly_summary.csv
      data_quality_report.csv
      analysis_summary.json
    manufacturing_analytics.sqlite
  docs/
    data_dictionary.md
    data_limitations.md
    kpi_definitions.md                  # New
    reconciliation.md                   # New
  powerbi/
    ManufacturingOperationsAnalytics/   # .pbip + TMDL semantic model + 4 report pages
    measures.dax                        # Updated with new KPI measures
    README.md                           # Updated
    model-and-build-guide.md            # Updated
  scripts/
    build_powerbi_project.mjs           # Updated (local File.Contents, new tables/measures)
  sql/
    postgres_schema.sql                 # Updated with new tables/views
    load_postgres.sql                   # Updated with new table loads
  src/
    etl.py                              # Enhanced
    kpis.py                             # New
    reconciliation.py                   # New
  tests/
    test_etl.py
    test_powerbi_reconciliation.py
    test_kpis.py                        # New
    test_reconciliation.py              # New
    test_sql_views.py                   # New
  Manufacturing_Operations_Analytics.xlsx
  LICENSE                               # MIT (original author)
  LICENSE-DATA.md                       # CC BY 4.0 attribution + modifications disclosure
  README.md
  requirements.txt
```

---

## Reproduce the project

```bash
# Create a virtual environment and install dependencies
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # Windows
# or: source .venv/bin/activate  # Linux/Mac
pip install -r requirements.txt

# Run the ETL (verifies source MD5 before processing)
python src/etl.py

# Run all 34 tests
python -m unittest discover -s tests -v
```

The ETL is deterministic: running it twice produces byte-identical outputs.

---

## Open and refresh the Power BI report

1. Open `powerbi/ManufacturingOperationsAnalytics/Manufacturing Operations Analytics.pbip` in Power BI Desktop.
2. Select **Home → Refresh**. The model now reads from local `data/processed/` CSV files via `File.Contents` (no GitHub raw URL required).
3. Run `python -m unittest discover -s tests -v` to verify the headline reconciliations.
4. Review the new measures and tables: `Events per Operating Hour`, `Long Stop Downtime Share`, `Hourly Output Reconciliation Gap`, `Daily Downtime Reconciliation Gap Minutes`, `Fact Daily Line Performance`, `Reconciliation Report`, `KPI Catalogue`.
5. Save as `.pbix` or export `.pbit` from Power BI Desktop if a native binary/template is needed.

The report uses **Operational Efficiency**, not OEE. Full OEE would require ideal-cycle and quality/reject data that the public source does not provide.

---

## Data source and licence

**Dataset:** David, G. A., Monson, P. M. C., & Soares Junior, C. *Industrial Production Time-Series Dataset from a Beverage Bottling Line*. Zenodo. https://doi.org/10.5281/zenodo.18146866

**Dataset licence:** Creative Commons Attribution 4.0 International (CC BY 4.0). Full attribution, verified MD5 (`d9c095d5eba8706ac7dda92af63f5c35`), and a modifications disclosure are recorded in `LICENSE-DATA.md`.

**Code licence:** The transformation code, documentation, and dashboard specification in this repository are reused under the MIT licence in `LICENSE` (original copyright: James Agba).

**Attribution:** When using or redistributing this project or any adapted form of it, credit both the original project (James Agba, agbajames/manufacturing-operations-analytics) and the dataset (David, Monson & Soares Junior, Zenodo DOI 10.5281/zenodo.18146866, CC BY 4.0).

---

## Original project credit

This repository is adapted from **[manufacturing-operations-analytics](https://github.com/agbajames/manufacturing-operations-analytics)** by James Agba. The original implementation — dataset, ETL pipeline, star schema, Power BI report structure, tests, and documentation — provides the foundation for this work. All credit for the original concept and architecture goes to the original author.
