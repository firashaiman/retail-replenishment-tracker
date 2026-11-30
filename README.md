# Retail Replenishment Tracker

An Excel dashboard that shows which products need replenishment, which need a stock data check, and when sales are highest. The project tracks **20 products** at store `STR-1006` using a daily replay of historical retail sales and inventory data.

[Download the Excel workbook](./Retail%20Replenishment%20Tracker.xlsx?raw=true)

![Retail Replenishment Dashboard showing stock status, reorder priorities, overstock and weekday sales](screenshots/dashboard.png)

## Findings

For the **28 June 2025** snapshot:

| Metric | Result |
|---|---:|
| Products tracked | 20 |
| Out of stock | 1 |
| At or below the reorder point | 3 |
| No sales in the last seven days | 13 |
| Stock records needing review | 3 |
| Overstocked products | 0 |

**Sunday was the busiest weekday in the 28-day window**, averaging **2.75 units sold** across four Sundays. The dashboard places the out-of-stock product at the top of the replenishment list.

## How it works

| Tool | Role |
|---|---|
| Python | Combines historical sales and inventory records, then exports one dated CSV per run. |
| Windows Task Scheduler | Runs the Python exporter daily to simulate a new inventory file arriving. |
| Power Query | Combines the daily CSVs, identifies the latest stock snapshot, and calculates reorder and overstock flags. |
| Excel | Displays the stock summary, replenishment priorities, and weekday sales chart. |

The scheduled task produces the next CSV. In Excel, **Data → Refresh All** loads the new file and updates the dashboard.

![Power Query combining two dated inventory CSVs into one table](screenshots/power-query-import.png)

## Replenishment rules

- **Reorder point** = average daily units sold over the last seven days × supplier lead time + safety stock, rounded up. This demo assumes a **7-day lead time** and **2 units of safety stock**.
- **Days of stock cover** = stock on hand ÷ average daily units sold. Products with **more than 28 days** of cover are flagged as overstocked.
- **Zero recent sales** is flagged separately because there is no positive sales rate to estimate stock cover. Missing or negative stock balances are flagged for review.
- **Average sales by weekday** uses the latest 28 consecutive dates, including days with zero sales.

## Run locally

1. Download the [source dataset](https://data.mendeley.com/datasets/27x8mjm8k4/1). Create a `source_data` folder beside `export_daily_inventory.py` and put these files inside:
   - `retail_inventory_ml_apl.csv`
   - `retail_sales_ml_apl.csv`
2. From the project folder, run the exporter in PowerShell:

   ```powershell
   py .\export_daily_inventory.py
   ```

   Each run creates one CSV in `daily_exports`. Run it 28 times from an empty export folder to reproduce the dashboard’s first four weeks.
3. Open the workbook in desktop Excel. In Power Query, change the `daily_exports` query’s **Source** step to point to your local `daily_exports` folder. Select **Close & Load**, then **Data → Refresh All**.
4. For daily exports, configure Windows Task Scheduler to run `python.exe` with the full path to `export_daily_inventory.py` as its argument.

## Data source

Jimmy Smith, *Retail Transactions and Stocks Data*, version 1. [Mendeley Data](https://doi.org/10.17632/27x8mjm8k4.1)
