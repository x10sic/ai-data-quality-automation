# Power BI Dashboard Guide — AutoDQ

Connect Power BI Desktop to the pipeline's output and build the dashboard
below. Two options:

- **Postgres:** Get Data → PostgreSQL, server `localhost:5432`, database
  `autodq`, import `orders`, `customers`, `payments`, `dq_scores`, `anomalies`.
- **CSV (no database):** Get Data → Text/CSV and import
  `data/processed/orders_clean.csv`, `dq_scores.csv`, `anomalies.csv`.

Import (don't DirectQuery) and let Power BI auto-detect relationships on
`customer_id` (customers ↔ orders) and `order_id` (orders ↔ payments).

## DAX measures (create in the `orders` table)

```dax
Total Revenue = SUM(orders[line_total])

Total Orders = COUNTROWS(orders)

Avg Order Value = DIVIDE([Total Revenue], [Total Orders])

Clean Rate % = DIVIDE(SUM(dq_scores[rows_clean]), SUM(dq_scores[rows_in]))

Anomaly Count = COUNTROWS(anomalies)

High Severity Anomalies =
    CALCULATE(COUNTROWS(anomalies), anomalies[severity] = "high")
```

## Page 1 — Data quality overview

| Visual | Fields |
|---|---|
| 4 KPI cards | Clean Rate %, Total Revenue, Total Orders, High Severity Anomalies |
| Bar chart | X: source, Y: overall (from `dq_scores`) |
| Stacked bar | X: source, Y: issue counts (`issue_missing_required_values`, `issue_duplicate_keys`, `issue_orphan_references`) |
| Table | source, rows_in, rows_clean, overall, dq_completeness, dq_validity, dq_consistency |
| Slicers | source |

## Page 2 — Anomalies & revenue at risk

| Visual | Fields |
|---|---|
| Table | source, record_id, type, severity, detail (from `anomalies`) |
| Donut | Legend: type, Values: Anomaly Count |
| Bar chart | Y: severity, X: Anomaly Count |
| Line chart | X: order_date (month), Y: Total Revenue — clean orders only |

## Polish checklist

- [ ] Consistent theme + number formatting (₹, %) 
- [ ] Slicer selections sync across both pages
- [ ] A one-line insight under each visual (write what the data says, e.g.
      "Payments is the weakest source at X/100 — orphan order references")
- [ ] Export the .pbix next to this guide and screenshot both pages for
      the main README
