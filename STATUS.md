# Project Status

## Built

- Local Python CLI for importing eBay/Amazon inventory CSV files.
- Listing-age calculations, stale-SKU alerts, and stepped markdown suggestions.
- Markdown suggestions respect the entered cost floor and can be exported as a table, JSON, or CSV.
- Beginner-friendly README, MIT license, and pytest coverage.

## Run

From this folder, with Python 3.10 or newer:

```bash
python3 -m inventory_aging path/to/inventory.csv
```

For tests, install the optional test dependency and run `python3 -m pytest`.

## Verification

- `python3 -m pytest -q`: 14 passed.
- `python3 -m pip wheel --no-deps --no-build-isolation --wheel-dir /tmp/reseller-inventory-wheel .`: wheel built successfully.
- CLI help, Python compilation, and JSON report smoke test passed.

## Known gaps

- The tool reads a user-maintained CSV only; there is no marketplace API connection or automatic listing update.
- Suggestions use the supplied item cost as the floor; fees, shipping, taxes, and target profit are not calculated.
- Only eBay and Amazon platforms and ISO-formatted listing dates are supported.
