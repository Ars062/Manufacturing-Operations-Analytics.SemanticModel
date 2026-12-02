# Dataset licence and attribution

The included source workbook is:

**Industrial Production Time-Series Dataset from a Beverage Bottling Line**  
Gabriel Augusto David, Paulo Monteiro de Carvalho Monson and Cristiano Soares Junior  
DOI: https://doi.org/10.5281/zenodo.18146866  
Source: https://zenodo.org/records/18146866  
Licence: Creative Commons Attribution 4.0 International (CC BY 4.0)  
Downloaded: 2026-07-21  
MD5: `d9c095d5eba8706ac7dda92af63f5c35`

The transformation code, documentation and dashboard specification in this repository may be reused under the MIT licence in `LICENSE`.

## Attribution

When using or redistributing the dataset or any adapted/derived form of it (including the processed CSV outputs under `data/processed/`), attribute as follows:

> David, G. A., Monson, P. M. C., & Soares Junior, C. *Industrial Production Time-Series Dataset from a Beverage Bottling Line*. Zenodo. https://doi.org/10.5281/zenodo.18146866. Licensed under CC BY 4.0.

## Modifications (CC BY 4.0 adaptation notice)

The raw source workbook (`data/raw/production_raw.xlsx`) is preserved unchanged and its MD5 (`d9c095d5eba8706ac7dda92af63f5c35`) is verified before every ETL run. The processed CSV outputs under `data/processed/` are an adaptation of the dataset: they have been cleaned, typed, aggregated and enriched with derived columns, reconciliation flags and a KPI catalogue. Specifically:

- Rows are reshaped from the source sheets (`processed_hourly`, `daily_operation_summary`, `hourly_operation_breakdown`, `downtime_event_log`) into a star schema (`dim_date`, `dim_product`, `fact_daily_production`, `fact_hourly_performance`, `fact_downtime_events`, `fact_daily_line_performance`, `monthly_summary`).
- Duplicate raw hourly records are aggregated and counted; unmatched hour keys are retained with nulls rather than assumed to be zero.
- Derived columns are added (timestamps, date keys, calculated efficiencies, reconciliation variances, duration bands, production-day scoping).
- A `reconciliation_report` and `kpi_catalogue` are appended as audit artefacts.

No production results are fabricated. No unsupported KPI (targets, OEE, defects, costs, labour) is calculated. Changes made to the dataset are indicated here as required by CC BY 4.0 Section 3(a).

