# Manufacturing Operations Analytics

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Tests](https://github.com/agbajames/manufacturing-operations-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/agbajames/manufacturing-operations-analytics/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/Code-MIT-2BAE9B.svg)](LICENSE)

An end-to-end manufacturing analytics project that uses Python and SQL to transform real industrial filling-line data into an auditable star schema for production, efficiency and downtime analysis. The repository includes an editable Power BI Project (`.pbip`) with a TMDL semantic model, four PBIR report pages and screenshots captured from Power BI Desktop.

## Inspiration / Original project

This project is adapted from **[manufacturing-operations-analytics](https://github.com/agbajames/manufacturing-operations-analytics)** by James Agba, which provided the original implementation, dataset, ETL pipeline, star schema, Power BI report structure, tests, and documentation. All credit for the original concept, data dictionary, and foundational architecture goes to the original author.

## Power BI report pages

![Analytical workbook preview](assets/workbook_preview.png)

### Executive Overview

![Power BI Executive Overview](assets/powerbi/01-executive-overview.png)

### Production Performance

![Power BI Production Performance](assets/powerbi/02-production-performance.png)

### Downtime Analysis

![Power BI Downtime Analysis](assets/powerbi/03-downtime-analysis.png)

### Data Quality & Governance

![Power BI Data Quality and Governance](assets/powerbi/04-data-quality-governance.png)

## Business problem

Production managers need to understand where monitored time is being lost, whether throughput and operating efficiency are improving, and whether a small number of long stoppages account for disproportionate downtime.

This project answers:

1. How much was produced, and how efficiently was monitored time used?
2. How do output, operating time and downtime change by month, product and hour?
3. Are downtime losses driven by frequent short stops or infrequent long stops?
4. Which data-quality conditions must be resolved before operational decisions are made?

## Headline findings

- The source covers **56 production days** from 22 July 2022 to 10 February 2023, with **60,888 containers** and **212,358 litres** produced.
- Weighted operational efficiency was **42.7%**, calculated as operating hours divided by monitored hours. It is not an unweighted average of daily percentages.
- December delivered the highest monthly output at **16,051 units**, but operational efficiency was only **37.7%** across 15 production days. January recovered to **54.0%**.
- The event log contains **1,388 stoppages**. Median duration was **1.5 minutes**, while the maximum was nearly **350 minutes**, showing a strongly right-skewed loss pattern.
- Only **65 events** lasted at least 15 minutes, but they contributed **61.9% of event-recorded downtime**. This makes long-stop reduction a higher-value investigation than treating every event equally.
- The ETL identified six duplicate raw hourly records, 16 hour keys present in only one hourly source, and 15 daily time-reconciliation warnings. These remain visible in the governed output.

These findings are descriptive. The source has no stop-reason, machine or operator fields, so the analysis does not claim root causes.

## KPI coverage: supported versus unsupported

The dataset supports production output, throughput, downtime and operational-efficiency analysis. It does **not** contain fields for production targets, defects, rejects, costs, labour, scheduled capacity or ideal cycle time, so the following are deliberately **not calculated** and are recorded as unsupported in `docs/kpi_definitions.md` and `data/processed/kpi_catalogue.csv`:

- Production target attainment / actual vs planned (no target or plan fields)
- Capacity utilisation (no scheduled capacity or rated speed)
- Overall Equipment Effectiveness (OEE) and its availability / performance / quality components
- Quality rate, yield, defect rate and rejection trend (no quality outcome fields)
- Scrap / waste (no waste or scrap quantities)
- Production cost, cost per unit and material cost variance (no cost or ledger fields)
- Labour productivity (no labour hours or headcount)
- Energy / resource consumption (no meter data)

No business data is fabricated to fill these gaps. Every supported ratio is a weighted ratio calculated from additive components; row-level percentages are never averaged.

## Architecture

![Manufacturing analytics architecture](assets/diagrams/architecture.svg)

## Data model

![Manufacturing analytics dimensional model](assets/diagrams/data-model.svg)

All relationships shown are one-to-many from dimensions to fact tables. Fact tables are not joined directly; shared dimensions filter each fact at its native grain.

## Repository structure

```text
manufacturing-operations-analytics/
  .github/
    workflows/
  assets/
    diagrams/
    powerbi/
    workbook_preview.png
  data/
    raw/
    processed/
      fact_daily_line_performance.csv   # New: date-grain production line table
      reconciliation_report.csv         # New: auditable numeric reconciliation checks
      kpi_catalogue.csv                 # New: supported / unsupported KPI register
      ... (original seven CSV outputs)
    manufacturing_analytics.sqlite
  docs/
    data_dictionary.md
    data_limitations.md
    kpi_definitions.md                  # New: KPI formulas, assumptions, limitations
    reconciliation.md                   # New: reconciliation check definitions
  powerbi/
  scripts/
    build_powerbi_project.mjs
  sql/
    load_postgres.sql
    postgres_schema.sql
  src/
    etl.py
    kpis.py                             # New: pure KPI calculations
    reconciliation.py                   # New: numeric reconciliation checks
  tests/
    test_etl.py
    test_kpis.py                        # New: KPI calculation tests
    test_powerbi_reconciliation.py
    test_reconciliation.py              # New: reconciliation tests
  Manufacturing_Operations_Analytics.xlsx
  requirements.txt
```

## Reproduce the project

Create a virtual environment, install the requirements, and run:

```bash
python src/etl.py
python -m unittest discover -s tests -v
```

The ETL verifies the source MD5 before processing. It writes ten CSV outputs, an analysis summary and a SQLite database. Three additional tables are new: `fact_daily_line_performance` (date-grain line table), `reconciliation_report` (auditable numeric checks) and `kpi_catalogue` (supported / unsupported KPI register).

## Open and refresh the Power BI report

1. Open `powerbi/ManufacturingOperationsAnalytics/Manufacturing Operations Analytics.pbip` in Power BI Desktop.
2. Select **Home → Refresh** and use Anonymous Web credentials for the public GitHub source if prompted.
3. Run `python -m unittest discover -s tests -v` to verify the headline reconciliations.
4. Review filters, interactions, refresh instructions and expected totals in `powerbi/README.md`.
5. Save as `.pbix` or export `.pbit` from Power BI Desktop if a native binary/template is needed.

The report uses **Operational Efficiency**, not OEE. Full OEE would require ideal-cycle and quality/reject data that the public source does not provide.

## Data source and licence

David, G. A., Monson, P. M. C., & Soares Junior, C. *Industrial Production Time-Series Dataset from a Beverage Bottling Line*. Zenodo. https://doi.org/10.5281/zenodo.18146866

The dataset is licensed under CC BY 4.0. Full attribution and the verified checksum are recorded in `LICENSE-DATA.md`.
