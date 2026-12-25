import openpyxl


def _write_xlsx(path, rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    for row in rows:
        ws.append(row)
    wb.save(path)
    wb.close()


def test_import_products_valid_rows(app, mock_db, tmp_path):
    xlsx_path = tmp_path / "products.xlsx"
    long_name = "A" * 120
    _write_xlsx(
        xlsx_path,
        [
            ["SKU", "Product Name", "MRP", "Notes"],
            ["001", "  Basmati   Rice  ", "215.0", "ignored"],
            ["002", "Basmati Rice", 250, "different price"],
            ["003", long_name, "99.50", "120 chars"],
        ],
    )

    runner = app.test_cli_runner()

    # --dry-run prints summary and writes nothing
    dry = runner.invoke(args=["import-products", str(xlsx_path), "--dry-run"])
    assert dry.exit_code == 0
    assert "Connected to database: dsm_test" in dry.output
    assert "Rows read: 3, Will add: 3, Skipped: 0" in dry.output
    assert mock_db["products"].count_documents({}) == 0

    # Confirming with "yes" inserts all 3 in one batch
    res = runner.invoke(args=["import-products", str(xlsx_path)], input="yes\n")
    assert res.exit_code == 0
    assert "Added 3 products." in res.output
    assert mock_db["products"].count_documents({}) == 3

    rice_215 = mock_db["products"].find_one({"name": "Basmati Rice", "price_paise": 21500})
    rice_250 = mock_db["products"].find_one({"name": "Basmati Rice", "price_paise": 25000})
    long_doc = mock_db["products"].find_one({"name": long_name, "price_paise": 9950})
    assert rice_215 is not None
    assert rice_250 is not None
    assert long_doc is not None


def test_import_products_bad_rows_skipped_with_reasons(app, mock_db, tmp_path):
    xlsx_path = tmp_path / "bad_rows.xlsx"
    _write_xlsx(
        xlsx_path,
        [
            ["Item", "Rate"],
            [None, None],                     # Row 2: blank row
            ["   ", 50],                      # Row 3: missing name
            ["X" * 121, 50],                  # Row 4: name > 120 chars
            ["Sugar", "0"],                   # Row 5: price <= 0
            ["Sugar", "10.123"],              # Row 6: > 2 decimal places
            ["Tea Powder", "45.50"],          # Row 7: valid
            ["tea   powder", "45.5"],         # Row 8: duplicate in file
        ],
    )

    runner = app.test_cli_runner()
    res = runner.invoke(args=["import-products", str(xlsx_path)], input="yes\n")
    assert res.exit_code == 0
    assert "Rows read: 7, Will add: 1, Skipped: 6" in res.output
    assert "Row 2: Blank row" in res.output
    assert "Row 3: Missing product name" in res.output
    assert "Row 4: Product name exceeds 120 characters" in res.output
    assert "Row 5:" in res.output
    assert "Row 6:" in res.output
    assert "Row 8: Duplicate in file" in res.output
    assert "Added 1 products." in res.output
    assert mock_db["products"].count_documents({}) == 1


def test_import_products_rerun_adds_nothing(app, mock_db, tmp_path):
    xlsx_path = tmp_path / "rerun.xlsx"
    _write_xlsx(
        xlsx_path,
        [
            ["Name", "Price"],
            ["Milk 500ml", "30"],
            ["Curd 200g", "25.50"],
        ],
    )

    runner = app.test_cli_runner()
    first = runner.invoke(args=["import-products", str(xlsx_path)], input="yes\n")
    assert first.exit_code == 0
    assert "Added 2 products." in first.output

    second = runner.invoke(args=["import-products", str(xlsx_path)])
    assert second.exit_code == 0
    assert "Rows read: 2, Will add: 0, Skipped: 2" in second.output
    assert "Row 2: Already exists in database" in second.output
    assert "Row 3: Already exists in database" in second.output
    assert "No new products to add." in second.output
    assert mock_db["products"].count_documents({}) == 2
