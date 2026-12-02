# Data limitations and analytical guardrails

- The dataset covers one beverage filling process and 56 production days, so findings should not be generalised to other facilities without validation.
- The daily table has 59 rows because three dates contain both 3-litre and 5-litre product records.
- Six raw hourly operations records share duplicate date-hour keys. They are aggregated, and their source count is retained.
- Sixteen transformed hourly records occur in only one of the two hourly source sheets. Missing output or operations data remains null rather than being assumed to be zero.
- Fifteen daily rows have more than 0.01 hours of difference between monitored time and operating time plus reported downtime. This is surfaced in the quality report.
- The downtime event log has no reason, machine, operator or work-centre field. Time patterns are descriptive and must not be described as root causes.
- The source-published field is named `gallons_per_hour`; it is preserved as published even though other production fields use litres and units.
- The dataset does not contain the availability, ideal-cycle and quality components needed to calculate full OEE.
- The dataset contains **no production targets, plans or schedules**, so actual-vs-planned performance and production-target attainment cannot be calculated. No targets are invented.
- The dataset contains **no defect, rejection, scrap or quality-outcome fields**, so defect rates, rejection trends, yield and waste cannot be calculated. No quality data is invented.
- The dataset contains **no cost, price, labour, energy or resource-consumption fields**, so cost analysis, cost variances and labour productivity cannot be calculated. No cost data is invented.
- Eighteen downtime events (1.3%) fall outside the 56 production days (earliest event 13 January 2022, before first production day 22 July 2022). They are retained with `event_scope = 'Outside production coverage'` and excluded from production-day event metrics.
- Daily paused time and event-log duration do not fully reconcile (gap ≈ 395 minutes, 4.8% of daily downtime). The difference is disclosed in the reconciliation report, not allocated.
- Daily production units and hourly reported output do not fully reconcile (gap of 196 units across output-only hours). The difference is disclosed, not allocated.
- Findings are historical and descriptive. No causal claims should be made without operational context.
