# Retail Replenishment Tracker

An Excel dashboard that uses historical retail sales and inventory to answer a daily question: **Which products need replenishment, and where might we be holding too much stock?** The demo tracks 20 products at store `STR-1006` in Channel Alpha.

![Retail Replenishment Dashboard with stock status, replenishment priorities, overstock count and weekday sales](screenshots/dashboard.png)

## Results from the 28 June 2025 snapshot

- **4 products needed action**. One was out of stock and three reached their reorder points.
- **3 products needed stock data review**, and **13 had no sales in the prior seven days**.
- **0 products exceeded the 28-day stock-cover threshold** among products with a calculable stock cover.
- **Sunday led weekday sales**, averaging **2.75 units** across four Sundays.

## How it works

| Tool | Role |
| --- | --- |
| Python | Reads the two source CSVs and writes the next historical day as a dated inventory file. It matches each product and store to the stock record valid on that day and keeps sales and returns separate. |
| Windows Task Scheduler | Runs the Python exporter once a day. |
| Power Query | Combines the daily files, keeps the full history, and builds the latest stock and reorder views. |
| Excel | Displays status counts, a priority list with stockouts first, and average weekday sales across the last 28 dates. |

The data is a historical replay. The scheduled task creates the next CSV. **Data → Refresh All** loads it into Excel.

![Power Query combining two dated inventory exports into one table](screenshots/power-query-import.png)

## Replenishment rules

- **Reorder point** = average daily units sold over the last seven days × 7 lead-time days + 2 safety-stock units, rounded up. The lead time and safety stock are demo assumptions.
- **Days of stock cover** = stock on hand ÷ average daily units sold. A product with more than 28 days of cover is flagged as **Overstock**. Products with zero recent sales are flagged separately because they have no positive sales rate for this calculation.
- **Stock on hand** comes from the latest replayed date. Missing and negative stock values are flagged for review. A recorded zero is treated as a stockout.

## Run locally

1. Install Python 3 and use desktop Excel for Windows with Power Query and dynamic-array formulas such as `FILTER` and `SORT`.
2. Download `retail_inventory_ml_apl.csv` and `retail_sales_ml_apl.csv` into a `source_data` folder beside the script. [Retail Transactions and Stocks Data](https://data.mendeley.com/datasets/27x8mjm8k4/1)
3. Run the exporter in PowerShell. Each run creates one new file under `daily_exports`. Run it 28 times from an empty export folder to reproduce the first four weeks.

   ```powershell
   py .\export_daily_inventory.py
   ```

4. Open the workbook. Edit the **Source** step of the `daily_exports` query in Power Query and point it to your local `daily_exports` folder. Select **Close & Load**, then **Data → Refresh All**.
5. To schedule future runs, set a daily Windows Task Scheduler action with the full path to `python.exe` as the program and the quoted full path to `export_daily_inventory.py` as its argument.

## Data source

Jimmy Smith, *Retail Transactions and Stocks Data*, version 1. [Mendeley Data](https://doi.org/10.17632/27x8mjm8k4.1)
