"""Replay one historical day of retail sales and stock into an Excel-ready CSV."""

import argparse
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
EXPORTS = ROOT / "daily_exports_v2"
STORE = "STR-1006"
CHANNEL = "Channel Alpha"
PRODUCT_COUNT = 20
CALIBRATION_DAYS = 14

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


def select_products(sales, history, calibration_start, analysis_start):
    available = {}
    for product, periods in history.items():
        starts = [period[0] for period in periods]
        row = inventory_on(calibration_start, periods, starts)
        if row is not None and int(row["Qty on hand"]) > 0:
            available[product] = row

    demand = defaultdict(Decimal)
    for (day, product), (units_sold, _) in sales.items():
        if calibration_start <= day < analysis_start:
            demand[product] += units_sold
    ranked = sorted(available, key=lambda product: (-demand[product], product))
    if len(ranked) < PRODUCT_COUNT:
        raise ValueError(f"Only {len(ranked)} products had positive opening stock.")
    return [(product, available[product]) for product in ranked[:PRODUCT_COUNT]]


def write_export(output, rows):
    # Keep unfinished files outside the CSV pattern that Excel will import.
    with NamedTemporaryFile(
        mode="w", encoding="utf-8-sig", newline="", suffix=".tmp",
        dir=output.parent, delete=False,
    ) as file:
        temporary = Path(file.name)
        try:
            writer = csv.writer(file)
            writer.writerow(FIELDS)
            writer.writerows(rows)
            file.close()
            temporary.replace(output)
        finally:
            file.close()
            temporary.unlink(missing_ok=True)

    print(f"Created {output.parent.name}/{output.name} ({len(rows)} rows)")



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=1, help="Number of dates to export.")
    args = parser.parse_args()
    if args.days < 1:
        parser.error("--days must be positive")

    try:
        sales, calibration_start, last_day = load_sales()
        analysis_start = calibration_start + timedelta(days=CALIBRATION_DAYS)
        history = load_inventory()
        products = select_products(sales, history, calibration_start, analysis_start)
        EXPORTS.mkdir(exist_ok=True)
        exported = 0
        day = analysis_start
        while day <= last_day and exported < args.days:
            output = EXPORTS / f"inventory_{day.isoformat()}.csv"
            if not output.exists():
                rows = list(build_rows(day, products, history, sales))
                write_export(output, rows)
                exported += 1
            day += timedelta(days=1)
        if not exported:
            print("All historical analysis dates have already been exported.")
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"Export failed: {error}")


if __name__ == "__main__":
    main()
