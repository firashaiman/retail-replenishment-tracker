# Retail Replenishment Tracker

An Excel and Power Query project that replays historical sales and inventory for store `STR-1006` in Channel Alpha. It tracks recorded stockouts, reorder flags, and stock data that needs review.

![Original Excel Power Query preview combining two dated inventory CSVs](screenshots/power-query-import.png)

The screenshot shows the initial folder import. The revised analysis below uses a separate 28-day reporting window.

## Revised analysis

I ranked products by recorded units sold from **1–14 June 2025**, among products with positive stock on 1 June. I froze the 20 selected SKUs before evaluating **15 June–12 July 2025**. The revised reporting window contains **560 product-day rows and 13 units sold**. Thursday averaged **1.00 unit** across four Thursdays. The results describe the selected products during this window. A sample this small is insufficient to establish a recurring sales peak.

The original export selected products using sales from the first day of its own reporting window. That design inflated the Sunday average. The revised export separates selection from measurement.

| Metric as of 12 July 2025 | Trailing 7 days | Trailing 28 days |
|---|---:|---:|
| Recorded stockouts | 5 | 5 |
| Reorder flags with recent sales and positive stock | 1 | 3 |
| Positive stock with no recorded sales in the window | 10 | 8 |
| Stock records needing review | 4 | 4 |
| Products with calculable days of stock cover | 1 of 20 | 5 of 20 |
| Above 28 days of stock cover | 0 of 1 | 3 of 5 |

Reorder point is rounded up from average daily units sold × **7 lead-time days** + **2 units of safety stock**. The lead time, safety stock, and 28-day cover limit are demo assumptions. A positive-stock product with no recent sales goes to a separate review category even if it is below its safety stock. Stock cover divides on-hand units by average daily units sold. Reorder and cover flags answer different questions and can overlap. The original workbook uses the seven-day calculation. The 28-day column above is a separate sensitivity analysis.

## Reproduce in Excel

[Download the Excel workbook template](./Retail%20Replenishment%20Tracker.xlsx?raw=true). It requires Microsoft 365 or Excel 2021 or later on Windows. The saved workbook is the **original demonstration snapshot**. Refresh it with the revised export before using the results.

1. Download the [source dataset](https://data.mendeley.com/datasets/27x8mjm8k4/1). Save `retail_inventory_ml_apl.csv` and `retail_sales_ml_apl.csv` in `source_data` beside the Python script.
2. From an empty `daily_exports_v2` folder, run `py .\export_daily_inventory.py --days 28`. This exports 15 June–12 July in one batch. Without `--days`, each run exports one date.
3. Open the workbook and edit the **Source** step of the `daily_exports` Power Query to point to the new `daily_exports_v2` directory. Choose **Close & Load → Data → Refresh All**. Verify that the dashboard date is **12 July 2025** and the history table has **560 rows**.
4. To continue the replay daily, configure Windows Task Scheduler to run the script without arguments. The initial four-week batch was run manually. The task generates a CSV, and Excel ingests it on refresh.

## Data source

Jimmy Smith, *Retail Transactions and Stocks Data*, version 1. [Mendeley Data](https://doi.org/10.17632/27x8mjm8k4.1)
