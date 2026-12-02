# Manufacturing Operations & Production Performance Analytics — Project Summary

**Repository:** https://github.com/Ars062/Manufacturing-Operations-Analytics.SemanticModel  
**Original project adapted from:** https://github.com/agbajames/manufacturing-operations-analytics (James Agba)  
**Dataset:** *Industrial Production Time-Series Dataset from a Beverage Bottling Line* — David, Monson & Soares Junior, Zenodo DOI 10.5281/zenodo.18146866 (CC BY 4.0)  
**Role alignment:** Operations Performance Analyst / Manufacturing Data Analyst  
**Status:** Complete — 34 tests passing, ETL deterministic, Power BI model verified  

---

## 1. Project Overview

Adapted and extended an existing manufacturing analytics repository into a professional Operations Performance Analytics project. The project transforms real industrial filling-line production data into an auditable star schema with production KPIs, downtime analysis, operational efficiency metrics, data-quality validation, numeric reconciliation checks, and a version-controlled Power BI semantic model.

**Key constraint honored:** No business data was fabricated. KPIs that the dataset cannot support (production targets, OEE, defect rates, costs, labour productivity, capacity utilisation) are explicitly documented as unsupported rather than invented.

---

## 2. What Was Built / Changed

### A. Data Engineering (Python / Pandas ETL)

**New module `src/kpis.py`** — Pure Python/Pandas KPI calculation library:
- Weighted operational efficiency (operating ÷ monitored hours, never an average of row-level percentages)
- Downtime share, throughput per operating hour, average daily output
- Long-stop analysis (≥15 min): event count, event rate, downtime share by minutes, P90/P95 durations
- Rolling 7-production-day output and cumulative production output
- Stoppage frequency per operating hour, events per production day
- KPI catalogue builder: registers 37 KPIs (22 supported / 15 unsupported) with formulas, source fields, and limitations

**New module `src/reconciliation.py`** — Auditable numeric reconciliation:
- 10 reconciliation checks comparing independent source representations of the same quantity
- Daily production units vs hourly reported output (gap: 196 units, 0.32%)
- Daily paused time vs event-log duration (gap: ~395 minutes, 4.8%)
- Published litres vs units × container size (PASS, exact identity)
- Reported vs timestamp-derived event duration (PASS, zero variance)
- Monthly vs daily unit totals (PASS)
- Line fact vs daily fact aggregation (PASS)
- Production-day event coverage (1,370 of 1,388 events on production days; 18 outside retained & disclosed)
- Hourly source match rate (259 of 275 hour keys matched; 16 unmatched retained with nulls)
- Daily time reconciliation (15 rows flagged for review)
- Date dimension coverage (PASS)

**Enhanced `src/etl.py`:**
- Builds `fact_daily_line_performance` (date-grain line table, 56 rows)
- Builds `reconciliation_report` and `kpi_catalogue`
- Scopes downtime events to production days; adds `is_production_day` and `event_scope` columns
- Verifies source MD5 (`d9c095d5...`) before every run — raw workbook preserved unchanged
- Writes 10 CSV outputs + `analysis_summary.json` + SQLite database
- Creates SQLite views: `vw_daily_line_performance`, `vw_monthly_performance`, `vw_reconciliation`, `vw_kpi_catalogue`, `vw_downtime_profile`
- Deterministic: two consecutive runs produce byte-identical outputs

### B. Automated Testing (34 tests, all passing)

| Test file | Tests | Purpose |
|-----------|-------|---------|
| `tests/test_etl.py` | 4 | Source checksum, primary keys, business reconciliations, row counts |
| `tests/test_powerbi_reconciliation.py` | 8 | Headline KPI lock, dataset counts, TMDL data types, measure table naming, duration-band sort, ISO date handling |
| `tests/test_kpis.py` | 9 | Safe divide, weighted ratios, long-stop metrics, daily line aggregation, monthly aggregates, KPI catalogue classification |
| `tests/test_reconciliation.py` | 6 | Report structure, output gap retention, litres identity, event duration, event coverage, status validity |
| `tests/test_sql_views.py` | 7 | Table/view existence, output consistency, reconciliation statuses, KPI catalogue markers |

### C. Power BI Semantic Model & Report (`.pbip` / TMDL)

**Updated `powerbi/measures.dax`** — Added 8 measures:
- Events per Operating Hour
- Downtime Events per Production Day
- Long Stop Minutes
- Long Stop Downtime Share
- Downtime Events on Production Days
- Hourly Output Reconciliation Gap
- Daily Downtime Reconciliation Gap Minutes
- Plus existing: Operational Efficiency, Downtime Share, Units per Operating Hour, Long Stop Event Rate, etc.

**Updated `scripts/build_powerbi_project.mjs`:**
- Generates 4 report pages (Executive Overview, Production Performance, Downtime Analysis, Data Quality & Governance)
- Adds TMDL tables: Fact Daily Line Performance, Monthly Summary, Reconciliation Report, KPI Catalogue
- Adds model relationships for the new line table
- **Fixed data source:** switched from `Web.Contents` (GitHub raw URLs) to `File.Contents` (local CSVs) so the report opens correctly in Power BI Desktop without blank columns
- Generates TMDL with correct `sourceColumn` mappings matching CSV headers

**Updated `powerbi/README.md` and `model-and-build-guide.md`** — New tables, measures, relationships, and refresh instructions

### D. SQL (PostgreSQL-ready schema)

**Updated `sql/postgres_schema.sql`:**
- New tables: `fact_daily_line_performance`, `reconciliation_report`, `kpi_catalogue`
- New views: `vw_daily_line_performance`, `vw_kpi_support`, `vw_reconciliation_summary`, `vw_downtime_profile`
- Indexes on date keys and event scope

**Updated `sql/load_postgres.sql`** — `\copy` commands for all 10 processed tables

### E. Documentation

| File | Content |
|------|---------|
| `README.md` | Full project description, changes made, supported/unsupported KPIs, actual results, reproduction steps, attribution |
| `docs/kpi_definitions.md` | Every KPI: formula, grain, source fields, assumptions, limitations, support status |
| `docs/reconciliation.md` | All 10 checks: tolerances, PASS/REVIEW meanings, current results |
| `docs/data_dictionary.md` | Expanded to cover new line table, reconciliation report, KPI catalogue |
| `docs/data_limitations.md` | Guardrails: no targets, no OEE components, no quality fields, no cost fields, no labour fields, event scope gaps |
| `LICENSE-DATA.md` | CC BY 4.0 attribution + modifications disclosure (required by CC BY 4.0 §3(a)) |

---

## 3. Dataset Profile (Actual Source Data)

| Metric | Value |
|--------|-------|
| Source | Beverage bottling line, Industrial Production Time-Series Dataset (Zenodo) |
| Date range | 22 Jul 2022 – 10 Feb 2023 |
| Production days | 56 |
| Daily fact rows | 59 (3 dates have both 3L and 5L product records) |
| Production units | 60,888 containers |
| Litres produced | 212,358 L |
| Monitored hours | 238.655 |
| Operating hours | 101.809 |
| Downtime hours | 137.564 |
| Hourly fact rows | 275 |
| Downtime events | 1,388 |
| Products | 3-litre and 5-litre containers |

---

## 4. Headline KPI Results

| KPI | Value | Notes |
|-----|-------|-------|
| Weighted operational efficiency | 42.66% | Operating ÷ monitored hours (weighted, not averaged) |
| Downtime share of monitored time | 57.64% | |
| Average daily output | 1,087 units | Per production day |
| Units per operating hour | 598 | Throughput during effective runtime |
| Downtime events | 1,388 | Source event log |
| Median event duration | 1.5 minutes | Right-skewed distribution |
| P90 event duration | 6.5 minutes | |
| Long stops (≥15 min) | 65 events | 4.68% of all events |
| Long-stop share of event minutes | 61.87% | Time-weighted concentration |
| Events per operating hour | 13.46 | Stoppage frequency |
| Events per production day | 24.46 | |

---

## 5. Data Quality & Reconciliation (5 PASS / 5 REVIEW)

| Check | Status | Detail |
|-------|--------|--------|
| Published litres vs units × container size | PASS | Exact identity, zero variance |
| Reported vs calculated event duration | PASS | Zero variance |
| Monthly vs daily unit totals | PASS | |
| Line fact vs daily fact units | PASS | |
| Date dimension coverage | PASS | 394 days |
| Daily vs hourly output | REVIEW | 196-unit gap (0.32%) — 13 output-only hours; disclosed, not allocated |
| Daily vs event downtime | REVIEW | ~395-minute gap (4.8%) — timing/scope difference; disclosed, not allocated |
| Events on production days vs all events | REVIEW | 18 events outside production coverage retained |
| Hourly source match rate | REVIEW | 16 unmatched hour keys retained with nulls |
| Daily time reconciliation | REVIEW | 15 rows flagged; components not adjusted |

---

## 6. KPIs Explicitly NOT Calculated (No Fabrication)

The following are documented as **unsupported** in `data/processed/kpi_catalogue.csv` because the source fields do not exist:

- Production target attainment / actual vs planned
- Capacity utilisation
- Overall Equipment Effectiveness (OEE) and availability/performance/quality components
- Defect rate / rejection trend / quality yield / scrap
- Production cost / cost per unit / material cost variance
- Labour productivity
- Energy / resource consumption
- Changeover time

---

## 7. Skills & Technologies Demonstrated

- **Python / Pandas / NumPy** — ETL pipeline, KPI calculations, reconciliation logic
- **SQLite / PostgreSQL** — Star schema design, views, indexes, data loading
- **Power BI / TMDL / DAX** — Semantic model, measures, report pages, local file data source
- **Git / GitHub** — Version control, CI workflow, repository adaptation
- **Data validation & reconciliation** — Primary keys, business rules, gap disclosure
- **Documentation** — Data dictionary, KPI definitions, limitations, attribution, CC BY 4.0 compliance

---

## 8. CV / Resume Description (Copy-Paste Ready)

> **Manufacturing Operations & Production Performance Analytics**  
> Adapted an existing open-source manufacturing analytics repository into a production-ready operations performance project using real industrial bottling-line data (Zenodo CC BY 4.0). Built a Python/Pandas ETL pipeline producing a star schema (date, product, daily production, hourly performance, downtime events) with 10 validation outputs and a SQLite database. Developed 22 supported KPIs including weighted operational efficiency (42.66%), downtime share (57.6%), long-stop concentration (61.87% of event minutes from 4.68% of events), and rolling production trends. Created 10 auditable numeric reconciliation checks (5 PASS, 5 REVIEW) disclosing data gaps without allocating or fabricating values. Explicitly documented 15 unsupported KPIs (OEE, defects, costs, labour, targets) to prevent data fabrication. Extended a 4-page Power BI `.pbip` TMDL semantic model with 8 new DAX measures and fixed the data source to local files for reliable rendering. Wrote 34 unit tests (all passing) covering ETL, KPI calculations, reconciliation, and SQL views. Preserved original MIT licence and provided full CC BY 4.0 dataset attribution with modifications disclosure.

---

## 9. How to Reproduce

```bash
# Clone
git clone https://github.com/Ars062/Manufacturing-Operations-Analytics.SemanticModel.git
cd Manufacturing-Operations-Analytics.SemanticModel

# Install
python -m venv .venv
pip install -r requirements.txt

# Run ETL (verifies source MD5)
python src/etl.py

# Run all tests
python -m unittest discover -s tests -v   # 34 tests, all passing

# Open Power BI
# Open powerbi/ManufacturingOperationsAnalytics/Manufacturing Operations Analytics.pbip
# Home → Refresh (reads local data/processed/ CSVs via File.Contents)
```

---

**Repository:** https://github.com/Ars062/Manufacturing-Operations-Analytics.SemanticModel  
**Original project credit:** https://github.com/agbajames/manufacturing-operations-analytics (James Agba)  
**Dataset credit:** David, Monson & Soares Junior, Zenodo 10.5281/zenodo.18146866 (CC BY 4.0)
