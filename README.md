# Reseller Inventory Aging CLI

A small, local-first Python tool for spotting older eBay and Amazon listings and getting cost-protected markdown suggestions from a CSV file. It runs on your computer, makes no network requests, and does not change your inventory file or marketplace listings.

Created by **Asdale Dynamics, LLC**.

## What it does

- Calculates how many days each listing has been live.
- Flags listings at or beyond the stale-age threshold (30 days by default).
- Suggests a 10% markdown once stale, with another 10 percentage points for each additional 30 days, up to 30% by default.
- Never suggests a price below the cost entered in your CSV.
- Prints a readable table or machine-friendly JSON/CSV.

These are decision-support suggestions, not automatic repricing. Shipping, marketplace fees, taxes, and desired profit are not included in the cost calculation.

## Requirements

Python 3.10 or newer. The CLI itself uses only the Python standard library. Install pytest to run the test suite.

## Prepare your inventory CSV

Create a UTF-8 CSV with these required column names:

| Column | Meaning |
| --- | --- |
| `sku` | Your unique SKU for each row |
| `platform` | `eBay` or `Amazon` |
| `listed_date` | Listing date in `YYYY-MM-DD` format |
| `price` | Current listing price |
| `cost` | Your item's cost, used as the markdown floor |
| `title` | Optional item description |

Example:

```csv
sku,platform,listed_date,price,cost,title
LAMP-001,eBay,2026-10-01,39.99,18.50,Brass desk lamp
BOOK-014,Amazon,2026-11-10,14.95,6.00,Used hardcover book
```

Keep your source CSV private if it contains business-sensitive information. The example uses fictional inventory.

## Run it

From this folder:

```bash
python -m inventory_aging inventory.csv
```

For repeatable results, choose a reporting date:

```bash
python -m inventory_aging inventory.csv --as-of 2026-11-25
```

Tune the stale age and markdown schedule:

```bash
python -m inventory_aging inventory.csv --stale-days 45 --discount 8 --step-days 20 --max-discount 24
```

Export a report for another tool:

```bash
python -m inventory_aging inventory.csv --format json
python -m inventory_aging inventory.csv --format csv
```

Options:

- `--as-of YYYY-MM-DD`: report date; defaults to today.
- `--stale-days N`: age that first triggers a stale alert; defaults to 30.
- `--discount PERCENT`: initial stale markdown percentage; defaults to 10.
- `--step-days N`: add the initial percentage again after each additional N days; defaults to 30.
- `--max-discount PERCENT`: cap the markdown; defaults to 30.
- `--format table|json|csv`: output style; defaults to `table`.

The suggested price is rounded to cents and never falls below `cost`. A listing already at or under cost will not receive a markdown below cost. Fix invalid rows before rerunning; errors identify the CSV row or missing data.

## Install as a command (optional)

```bash
python -m pip install .
inventory-aging inventory.csv
```

## Run tests

```bash
python -m pip install -e ".[test]"
pytest
```

## License

MIT. See [LICENSE](LICENSE).
