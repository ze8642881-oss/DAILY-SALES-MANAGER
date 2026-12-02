from collections.abc import Iterable

from app.errors import ApiError
from app.services.money import MAX_CASH_PAISE, parse_rupees_to_paise


def compute_purchase_total(unit_price_paise: int, quantity: int) -> int:
    """Compute purchase line total in paise from integer price and quantity."""
    if unit_price_paise < 0 or quantity < 1:
        raise ValueError("unit_price_paise must be >= 0 and quantity must be >= 1")
    return unit_price_paise * quantity


def compute_daily_summary(purchases: Iterable[dict]) -> dict:
    """Aggregate purchase totals by payment method in integer paise."""
    cash_sales = 0
    gpay_sales = 0
    count = 0

    for purchase in purchases:
        amount = int(purchase["total_paise"])
        method = purchase["payment_method"]
        if method == "CASH":
            cash_sales += amount
        elif method == "GPAY":
            gpay_sales += amount
        else:
            raise ValueError(f"Unknown payment method: {method}")
        count += 1

    return {
        "total": cash_sales + gpay_sales,
        "cash": cash_sales,
        "gpay": gpay_sales,
        "count": count,
    }


def parse_reconciliation_inputs(payload: dict) -> tuple[int, int | None, int | None]:
    """Validate and parse opening cash and optional opening/closing payments into paise."""
    if not isinstance(payload, dict):
        raise ApiError("INVALID_REQUEST", "Please enter valid cash details.", 400)

    if "opening_cash" not in payload or payload.get("opening_cash") in (None, ""):
        raise ApiError(
            "OPENING_CASH_REQUIRED",
            "Please enter the opening cash amount.",
            400,
        )

    opening_cash_paise = parse_rupees_to_paise(
        payload.get("opening_cash"),
        allow_zero=True,
        max_paise=MAX_CASH_PAISE,
        field_label="opening cash",
        invalid_code="OPENING_CASH_INVALID",
    )

    raw_opening_paid = payload.get("opening_cash_paid")
    opening_cash_paid_paise = None
    if raw_opening_paid is not None:
        opening_cash_paid_paise = parse_rupees_to_paise(
            raw_opening_paid,
            allow_zero=True,
            max_paise=MAX_CASH_PAISE,
            field_label="opening cash paid",
            invalid_code="OPENING_PAID_INVALID",
        )

    raw_closing_paid = payload.get("closing_cash_paid")
    closing_cash_paid_paise = None
    if raw_closing_paid is not None:
        closing_cash_paid_paise = parse_rupees_to_paise(
            raw_closing_paid,
            allow_zero=True,
            max_paise=MAX_CASH_PAISE,
            field_label="closing cash paid",
            invalid_code="CLOSING_PAID_INVALID",
        )

    return opening_cash_paise, opening_cash_paid_paise, closing_cash_paid_paise


def compute_reconciliation(
    purchases: Iterable[dict],
    opening_cash_paise: int,
    opening_cash_paid_paise: int | None = None,
    closing_cash_paid_paise: int | None = None,
) -> dict:
    """Calculate and validate end-of-day sales and cash balances (all in paise)."""
    if opening_cash_paise < 0 or opening_cash_paise > MAX_CASH_PAISE:
        raise ApiError(
            "OPENING_CASH_INVALID",
            "The opening cash amount is not valid.",
            400,
        )

    if opening_cash_paid_paise is not None:
        if opening_cash_paid_paise < 0 or opening_cash_paid_paise > MAX_CASH_PAISE:
            raise ApiError(
                "OPENING_PAID_INVALID",
                "The opening cash paid amount is not valid.",
                400,
            )
        if opening_cash_paid_paise > opening_cash_paise:
            raise ApiError(
                "OPENING_PAID_EXCEEDS_CASH",
                "Opening cash paid cannot be more than opening cash.",
                400,
            )

    opening_balance = opening_cash_paise - (opening_cash_paid_paise or 0)
    summary = compute_daily_summary(purchases)
    cash_sales = summary["cash"]
    gpay_sales = summary["gpay"]
    sale = summary["total"]

    cash = opening_balance + cash_sales
    total = opening_balance + sale

    if closing_cash_paid_paise is not None:
        if closing_cash_paid_paise < 0 or closing_cash_paid_paise > MAX_CASH_PAISE:
            raise ApiError(
                "CLOSING_PAID_INVALID",
                "The closing cash paid amount is not valid.",
                400,
            )
        if closing_cash_paid_paise > cash:
            raise ApiError(
                "CLOSING_PAID_EXCEEDS_CASH",
                "Closing cash paid cannot be more than available cash.",
                400,
            )

    closing_balance = cash - (closing_cash_paid_paise or 0)

    return {
        "opening_cash_paise": opening_cash_paise,
        "opening_cash_paid_paise": opening_cash_paid_paise,
        "closing_cash_paid_paise": closing_cash_paid_paise,
        "totals": {
            "sale": sale,
            "gpay": gpay_sales,
            "cash_sales": cash_sales,
            "opening_balance": opening_balance,
            "cash": cash,
            "total": total,
            "closing_balance": closing_balance,
        },
    }
