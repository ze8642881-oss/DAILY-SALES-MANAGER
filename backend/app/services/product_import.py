from datetime import datetime, timezone

import openpyxl

from app.errors import ApiError
from app.routes.products import MAX_PRODUCT_NAME_LENGTH
from app.services.money import MAX_PRICE_PAISE, parse_rupees_to_paise

NAME_HEADERS = {"name", "product", "product name", "item"}
PRICE_HEADERS = {"price", "rate", "mrp", "amount"}


def _normalize_header(value) -> str:
    if value is None:
        return ""
    return " ".join(str(value).strip().lower().split())


def _collapse_spaces(value) -> str:
    if value is None:
        return ""
    return " ".join(str(value).strip().split())


def plan_product_import(db, filepath: str) -> dict:
    """Read the first sheet of an .xlsx file and classify rows to add vs skip."""
    wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
    try:
        sheet = wb.worksheets[0]
        rows_iter = sheet.iter_rows(values_only=True)
        try:
            header_row = next(rows_iter)
        except StopIteration:
            raise ValueError("The spreadsheet is empty (no header row found).")

        headers_found = [
            "" if cell is None else str(cell).strip()
            for cell in header_row
        ]
        name_col = None
        price_col = None

        for idx, raw_header in enumerate(header_row):
            norm = _normalize_header(raw_header)
            if name_col is None and norm in NAME_HEADERS:
                name_col = idx
            elif price_col is None and norm in PRICE_HEADERS:
                price_col = idx

        missing = []
        if name_col is None:
            missing.append("Name")
        if price_col is None:
            missing.append("Price")
        if missing:
            raise ValueError(
                f"Missing required column(s): {', '.join(missing)}. "
                f"Headers found: {headers_found}"
            )

        existing_keys = {
            (doc["name_lower"], int(doc["price_paise"]))
            for doc in db["products"].find({}, {"name_lower": 1, "price_paise": 1})
        }
        file_seen_keys: set[tuple[str, int]] = set()

        rows_read = 0
        to_insert: list[dict] = []
        skipped: list[tuple[int, str]] = []
        now = datetime.now(timezone.utc)

        for row_num, row in enumerate(rows_iter, start=2):
            rows_read += 1

            if row is None or all(
                cell is None or str(cell).strip() == "" for cell in row
            ):
                skipped.append((row_num, "Blank row"))
                continue

            raw_name = row[name_col] if name_col < len(row) else None
            raw_price = row[price_col] if price_col < len(row) else None

            name = _collapse_spaces(raw_name)
            if not name:
                skipped.append((row_num, "Missing product name"))
                continue

            if len(name) > MAX_PRODUCT_NAME_LENGTH:
                skipped.append(
                    (
                        row_num,
                        f"Product name exceeds {MAX_PRODUCT_NAME_LENGTH} characters",
                    )
                )
                continue

            if raw_price is None or str(raw_price).strip() == "":
                skipped.append((row_num, "Missing price"))
                continue

            try:
                price_paise = parse_rupees_to_paise(
                    raw_price,
                    allow_zero=False,
                    max_paise=MAX_PRICE_PAISE,
                    field_label="price",
                    invalid_code="PRICE_INVALID",
                )
            except ApiError as exc:
                skipped.append((row_num, exc.message))
                continue

            key = (name.lower(), price_paise)
            if key in existing_keys:
                skipped.append((row_num, "Already exists in database"))
                continue
            if key in file_seen_keys:
                skipped.append((row_num, "Duplicate in file"))
                continue

            file_seen_keys.add(key)
            to_insert.append(
                {
                    "name": name,
                    "name_lower": name.lower(),
                    "price_paise": price_paise,
                    "created_at": now,
                }
            )

        return {
            "database": db.name,
            "rows_read": rows_read,
            "to_insert": to_insert,
            "skipped": skipped,
        }
    finally:
        wb.close()
