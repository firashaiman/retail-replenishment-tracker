"""Replay one historical day of retail sales and stock into an Excel-ready CSV."""

import csv
import sys
from bisect import bisect_right
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source_data"
EXPORTS = ROOT / "daily_exports"
STORE = "STR-1006"
CHANNEL = "Channel Alpha"
PRODUCT_COUNT = 20

FIELDS = (
    "Date", "Store", "Sales Channel", "Product No", "Product Description",
    "Product Category", "Supplier", "Units Sold", "Units Returned",
    "Net Units Sold", "Stock On Hand", "Stock Data Flag",
)


def store_rows(filename):
    with (SOURCE / filename).open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            if row["Store"] == STORE and row["Sales Channel"] == CHANNEL:
                yield row


def load_sales():
    totals = defaultdict(lambda: [Decimal(0), Decimal(0)])
    dates = set()
    for row in store_rows("retail_sales_ml_apl.csv"):
        day = date.fromisoformat(row["Transaction Date"])
        dates.add(day)
        units = Decimal(row["Qty Sold"])
        amounts = totals[day, row["Product No"]]
        if row["Is Return"] == "1":
            amounts[1] -= units
        else:
            amounts[0] += units
    if not dates:
        raise ValueError(f"No sales records found for {STORE} / {CHANNEL}.")
    return totals, min(dates), max(dates)


def load_inventory():
    history = defaultdict(list)
    for row in store_rows("retail_inventory_ml_apl.csv"):
        history[row["Product No"]].append((
            date.fromisoformat(row["Start Date"]),
            date.fromisoformat(row["End Date"]),
            row,
        ))
    for product, periods in history.items():
        periods.sort(key=lambda period: period[0])
        previous_end = date.min
        for start, end, _ in periods:
            if start <= previous_end or end < start:
                raise ValueError(f"Invalid or overlapping inventory dates for {product}.")
            previous_end = end
    return history


def inventory_on(day, periods, starts):
    index = bisect_right(starts, day) - 1
    if index >= 0 and day <= periods[index][1]:
        return periods[index][2]
    return None


def build_rows(day, products, history, sales):
    for product, initial in products:
        periods = history[product]
        stock = inventory_on(day, periods, [period[0] for period in periods])
        details = stock if stock is not None else initial
        units_sold, units_returned = sales.get((day, product), (0, 0))
        quantity = None if stock is None else int(stock["Qty on hand"])
        flag = "Recorded"
        if quantity is None:
            flag = "Stock unknown"
        elif quantity < 0:
            flag = "Negative stock"
        elif quantity == 0:
            flag = "Zero stock"

        yield (
            day.isoformat(), STORE, CHANNEL, product,
            details["Product Description"], details["Product Category"],
            details["Supplier"], units_sold, units_returned,
            units_sold - units_returned, quantity, flag,
        )


def export_day():
    sales, first_day, last_day = load_sales()
    EXPORTS.mkdir(exist_ok=True)
    day = first_day
    while day <= last_day:
        output = EXPORTS / f"inventory_{day.isoformat()}.csv"
        if not output.exists():
            break
        day += timedelta(days=1)
    else:
        print("All historical dates have already been exported.")
        return

    history = load_inventory()
    # Use the first day's available assortment so later dates cannot change the sample.
    starting_stock = {}
    for product, periods in history.items():
        row = inventory_on(first_day, periods, [period[0] for period in periods])
        if row is not None and int(row["Qty on hand"]) > 0:
            starting_stock[product] = row
    ranked = sorted(
        starting_stock,
        key=lambda product: (-sales.get((first_day, product), (0, 0))[0], product),
    )
    products = [(product, starting_stock[product]) for product in ranked[:PRODUCT_COUNT]]
    if len(products) < PRODUCT_COUNT:
        raise ValueError(f"Only {len(products)} products had positive stock on {first_day}.")

    # Keep unfinished files outside the CSV pattern that Excel will import.
    with NamedTemporaryFile(
        mode="w", encoding="utf-8-sig", newline="", suffix=".tmp",
        dir=EXPORTS, delete=False,
    ) as file:
        temporary = Path(file.name)
        try:
            writer = csv.writer(file)
            writer.writerow(FIELDS)
            writer.writerows(build_rows(day, products, history, sales))
            file.close()
            temporary.replace(output)
        finally:
            file.close()
            temporary.unlink(missing_ok=True)

    print(f"Created daily_exports/{output.name} ({len(products)} rows)")


if __name__ == "__main__":
    try:
        export_day()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"Export failed: {error}")
