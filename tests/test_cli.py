import json

from inventory_aging.cli import main


def test_cli_json_report_for_local_inventory(tmp_path, capsys):
    path = tmp_path / "inventory.csv"
    path.write_text(
        "sku,platform,listed_date,price,cost\nSKU-1,eBay,2026-01-01,20,5\n",
        encoding="utf-8",
    )

    exit_code = main([str(path), "--as-of", "2026-02-01", "--format", "json"])

    captured = capsys.readouterr()
    records = json.loads(captured.out)
    assert exit_code == 0
    assert records[0]["sku"] == "SKU-1"
    assert records[0]["stale"] is True
    assert records[0]["suggested_price"] == "18.00"
    assert captured.err == ""


def test_cli_reports_input_errors(tmp_path, capsys):
    path = tmp_path / "bad.csv"
    path.write_text("sku,platform\nSKU-1,eBay\n", encoding="utf-8")

    exit_code = main([str(path)])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "Missing required CSV column" in captured.err


def test_cli_csv_output_has_header(tmp_path, capsys):
    path = tmp_path / "inventory.csv"
    path.write_text(
        "sku,platform,listed_date,price,cost\nSKU-1,Amazon,2026-01-01,20,5\n",
        encoding="utf-8",
    )

    assert main([str(path), "--as-of", "2026-02-01", "--format", "csv"]) == 0
    assert capsys.readouterr().out.startswith("sku,platform,title,listed_date,age_days")
