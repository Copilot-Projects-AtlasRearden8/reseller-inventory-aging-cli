"""Inventory loading and listing-age/markdown calculations."""

import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import TextIO


REQUIRED_COLUMNS = {"sku", "platform", "listed_date", "price", "cost"}
SUPPORTED_PLATFORMS = {"ebay": "eBay", "amazon": "Amazon"}
CENT = Decimal("0.01")


class InventoryError(ValueError):
    """Raised when an inventory CSV contains invalid or incomplete data."""


@dataclass(frozen=True)
class Listing:
    sku: str
    platform: str
    listed_date: date
    price: Decimal
    cost: Decimal
    title: str = ""


@dataclass(frozen=True)
class Recommendation:
    listing: Listing
    age_days: int
    stale: bool
    discount_rate: Decimal
    suggested_price: Decimal
    can_mark_down: bool


def _parse_money(value: str, column: str, row_number: int) -> Decimal:
    try:
        amount = Decimal(value.strip())
    except (InvalidOperation, AttributeError):
        raise InventoryError(
            f"Row {row_number}: {column} must be a valid number, got {value!r}."
        ) from None
    if not amount.is_finite() or amount < 0:
        raise InventoryError(
            f"Row {row_number}: {column} must be a finite, non-negative number."
        )
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def load_inventory(source: TextIO) -> list[Listing]:
    """Read and validate listings from a CSV text stream."""
    reader = csv.DictReader(source)
    if reader.fieldnames is None:
        raise InventoryError("The CSV is empty or is missing its header row.")

    headers = {name.strip() for name in reader.fieldnames if name}
    missing = REQUIRED_COLUMNS - headers
    if missing:
        raise InventoryError(
            "Missing required CSV column(s): " + ", ".join(sorted(missing)) + "."
        )

    listings: list[Listing] = []
    seen_skus: set[str] = set()
    for row_number, raw_row in enumerate(reader, start=2):
        if None in raw_row:
            raise InventoryError(f"Row {row_number}: contains more values than the header.")
        row = {key.strip(): (value or "").strip() for key, value in raw_row.items() if key}
        if not any(row.values()):
            continue

        sku = row.get("sku", "")
        if not sku:
            raise InventoryError(f"Row {row_number}: sku is required.")
        if sku in seen_skus:
            raise InventoryError(f"Row {row_number}: duplicate SKU {sku!r}.")
        seen_skus.add(sku)

        platform_value = row.get("platform", "").lower()
        if platform_value not in SUPPORTED_PLATFORMS:
            raise InventoryError(
                f"Row {row_number}: platform must be eBay or Amazon, got "
                f"{row.get('platform', '')!r}."
            )

        try:
            listed_date = date.fromisoformat(row.get("listed_date", ""))
        except ValueError:
            raise InventoryError(
                f"Row {row_number}: listed_date must use YYYY-MM-DD format."
            ) from None

        listings.append(
            Listing(
                sku=sku,
                platform=SUPPORTED_PLATFORMS[platform_value],
                listed_date=listed_date,
                price=_parse_money(row.get("price", ""), "price", row_number),
                cost=_parse_money(row.get("cost", ""), "cost", row_number),
                title=row.get("title", ""),
            )
        )
    return listings


def recommend(
    listing: Listing,
    as_of: date,
    stale_days: int = 30,
    base_discount: Decimal = Decimal("0.10"),
    step_days: int = 30,
    max_discount: Decimal = Decimal("0.30"),
) -> Recommendation:
    """Calculate age and a stepped discount, never suggesting below the item's cost."""
    age_days = (as_of - listing.listed_date).days
    if age_days < 0:
        raise InventoryError(f"SKU {listing.sku!r}: listed_date is in the future.")

    stale = age_days >= stale_days
    if stale:
        extra_steps = (age_days - stale_days) // step_days
        discount_rate = min(base_discount * (1 + extra_steps), max_discount)
    else:
        discount_rate = Decimal("0")

    if listing.price <= listing.cost:
        suggested_price = listing.price
    else:
        raw_suggested_price = (listing.price * (1 - discount_rate)).quantize(
            CENT, rounding=ROUND_HALF_UP
        )
        suggested_price = max(listing.cost, raw_suggested_price)
    can_mark_down = suggested_price < listing.price
    return Recommendation(
        listing=listing,
        age_days=age_days,
        stale=stale,
        discount_rate=discount_rate,
        suggested_price=suggested_price,
        can_mark_down=can_mark_down,
    )


def load_inventory_file(path: Path) -> list[Listing]:
    """Open and parse a UTF-8 CSV inventory file."""
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as source:
            return load_inventory(source)
    except OSError as exc:
        raise InventoryError(f"Could not read inventory file {path}: {exc.strerror}.") from exc
