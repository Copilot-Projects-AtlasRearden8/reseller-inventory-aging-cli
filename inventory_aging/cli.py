"""Command-line interface for inventory aging reports."""

import argparse
import csv
import json
import sys
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Sequence, TextIO

from .core import InventoryError, Recommendation, load_inventory_file, recommend


def _percent(value: str) -> Decimal:
    try:
        result = Decimal(value)
    except InvalidOperation:
        raise argparse.ArgumentTypeError("must be a number between 0 and 100") from None
    if not result.is_finite() or result < 0 or result > 100:
        raise argparse.ArgumentTypeError("must be a number between 0 and 100")
    return result / 100


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="inventory-aging",
        description="Find stale eBay and Amazon listings and suggest cost-protected markdowns.",
    )
    parser.add_argument("csv_file", type=Path, help="path to your local inventory CSV")
    parser.add_argument(
        "--as-of",
        type=date.fromisoformat,
        default=date.today(),
        metavar="YYYY-MM-DD",
        help="calculate listing age on this date (default: today)",
    )
    parser.add_argument(
        "--stale-days", type=int, default=30, help="days before a listing is stale (default: 30)"
    )
    parser.add_argument(
        "--discount",
        type=_percent,
        default=Decimal("0.10"),
        metavar="PERCENT",
        help="starting markdown percentage for stale listings (default: 10)",
    )
    parser.add_argument(
        "--step-days",
        type=int,
        default=30,
        help="add another markdown step after this many additional days (default: 30)",
    )
    parser.add_argument(
        "--max-discount",
        type=_percent,
        default=Decimal("0.30"),
        metavar="PERCENT",
        help="maximum markdown percentage (default: 30)",
    )
    parser.add_argument(
        "--format",
        choices=("table", "csv", "json"),
        default="table",
        help="report format (default: table)",
    )
    return parser


def _validate_options(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    if args.stale_days < 0:
        parser.error("--stale-days must be zero or greater")
    if args.step_days < 1:
        parser.error("--step-days must be at least 1")
    if args.discount > args.max_discount:
        parser.error("--discount cannot be greater than --max-discount")


def _record(result: Recommendation) -> dict[str, str | int | bool]:
    return {
        "sku": result.listing.sku,
        "platform": result.listing.platform,
        "title": result.listing.title,
        "listed_date": result.listing.listed_date.isoformat(),
        "age_days": result.age_days,
        "stale": result.stale,
        "current_price": f"{result.listing.price:.2f}",
        "cost": f"{result.listing.cost:.2f}",
        "discount_percent": f"{result.discount_rate * 100:.2f}",
        "suggested_price": f"{result.suggested_price:.2f}",
        "can_mark_down": result.can_mark_down,
    }


def _write_table(records: list[dict[str, str | int | bool]], output: TextIO) -> None:
    if not records:
        print("No inventory listings found.", file=output)
        return
    headers = (
        ("SKU", "sku"),
        ("Platform", "platform"),
        ("Age", "age_days"),
        ("Status", "stale"),
        ("Price", "current_price"),
        ("Suggest", "suggested_price"),
        ("Discount", "discount_percent"),
        ("Note", "can_mark_down"),
    )
    rows = []
    for record in records:
        rows.append(
            (
                str(record["sku"]),
                str(record["platform"]),
                f'{record["age_days"]}d',
                "STALE" if record["stale"] else "OK",
                f'${record["current_price"]}',
                f'${record["suggested_price"]}',
                f'{record["discount_percent"]}%',
                "markdown available" if record["can_mark_down"] else "at/under cost / no markdown",
            )
        )
    widths = [
        max(len(header), *(len(row[index]) for row in rows))
        for index, (header, _) in enumerate(headers)
    ]
    print("  ".join(header.ljust(widths[index]) for index, (header, _) in enumerate(headers)), file=output)
    print("  ".join("-" * width for width in widths), file=output)
    for row in rows:
        print("  ".join(value.ljust(widths[index]) for index, value in enumerate(row)), file=output)
    stale_count = sum(bool(record["stale"]) for record in records)
    print(f"\n{stale_count} stale listing(s) out of {len(records)}.", file=output)


def _write_report(records: list[dict[str, str | int | bool]], format_name: str, output: TextIO) -> None:
    if format_name == "json":
        json.dump(records, output, indent=2)
        output.write("\n")
    elif format_name == "csv":
        if records:
            writer = csv.DictWriter(output, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    else:
        _write_table(records, output)


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    _validate_options(args, parser)
    try:
        listings = load_inventory_file(args.csv_file)
        results = [
            recommend(
                listing,
                args.as_of,
                stale_days=args.stale_days,
                base_discount=args.discount,
                step_days=args.step_days,
                max_discount=args.max_discount,
            )
            for listing in listings
        ]
    except InventoryError as exc:
        print(f"inventory-aging: error: {exc}", file=sys.stderr)
        return 2

    _write_report([_record(result) for result in results], args.format, sys.stdout)
    return 0
