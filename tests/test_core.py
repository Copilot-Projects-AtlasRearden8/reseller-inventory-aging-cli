from datetime import date
from decimal import Decimal
from io import StringIO

import pytest

from inventory_aging.core import InventoryError, Listing, load_inventory, recommend


def test_load_inventory_normalizes_platform_and_reads_optional_title():
    listings = load_inventory(
        StringIO(
            "sku,platform,listed_date,price,cost,title\n"
            "SKU-1,ebay,2026-01-01,24.995,10,Desk lamp\n"
        )
    )

    assert listings == [
        Listing(
            "SKU-1",
            "eBay",
            date(2026, 1, 1),
            Decimal("25.00"),
            Decimal("10.00"),
            "Desk lamp",
        )
    ]


@pytest.mark.parametrize(
    ("csv_data", "message"),
    [
        ("sku,platform\nSKU-1,eBay\n", "Missing required CSV column"),
        (
            "sku,platform,listed_date,price,cost\nSKU-1,eBay,2026-01-01,-1,2\n",
            "price must be a finite, non-negative number",
        ),
        (
            "sku,platform,listed_date,price,cost\nSKU-1,eBay,2026-01-01,3,2\nSKU-1,Amazon,2026-01-02,4,2\n",
            "duplicate SKU",
        ),
        (
            "sku,platform,listed_date,price,cost\nSKU-1,etsy,2026-01-01,3,2\n",
            "platform must be eBay or Amazon",
        ),
        (
            "sku,platform,listed_date,price,cost\nSKU-1,eBay,not-a-date,3,2\n",
            "listed_date must use YYYY-MM-DD",
        ),
    ],
)
def test_load_inventory_rejects_bad_rows(csv_data, message):
    with pytest.raises(InventoryError, match=message):
        load_inventory(StringIO(csv_data))


def test_recommendation_is_not_stale_before_threshold():
    listing = Listing("A1", "Amazon", date(2026, 1, 1), Decimal("20"), Decimal("5"))

    result = recommend(listing, date(2026, 1, 30))

    assert result.age_days == 29
    assert not result.stale
    assert result.discount_rate == 0
    assert result.suggested_price == Decimal("20.00")


def test_recommendation_steps_discount_and_protects_cost():
    listing = Listing("A1", "Amazon", date(2026, 1, 1), Decimal("20"), Decimal("15"))

    result = recommend(listing, date(2026, 3, 2))

    assert result.age_days == 60
    assert result.stale
    assert result.discount_rate == Decimal("0.20")
    assert result.suggested_price == Decimal("16.00")
    assert result.can_mark_down


def test_recommendation_does_not_suggest_price_below_cost():
    listing = Listing("A1", "Amazon", date(2026, 1, 1), Decimal("10"), Decimal("9.50"))

    result = recommend(listing, date(2026, 2, 1))

    assert result.suggested_price == Decimal("9.50")
    assert result.can_mark_down


def test_recommendation_keeps_current_price_when_cost_is_higher():
    listing = Listing("A1", "Amazon", date(2026, 1, 1), Decimal("9"), Decimal("10"))

    result = recommend(listing, date(2026, 2, 1))

    assert result.suggested_price == Decimal("9")
    assert not result.can_mark_down


def test_future_listing_is_rejected():
    listing = Listing("A1", "eBay", date(2026, 2, 1), Decimal("10"), Decimal("5"))

    with pytest.raises(InventoryError, match="listed_date is in the future"):
        recommend(listing, date(2026, 1, 1))
