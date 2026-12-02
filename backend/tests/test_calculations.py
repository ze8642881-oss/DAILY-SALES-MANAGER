import pytest

from app.errors import ApiError
from app.services.calculations import (
    compute_daily_summary,
    compute_purchase_total,
    compute_reconciliation,
    parse_reconciliation_inputs,
)


def test_compute_purchase_total_and_daily_summary():
    assert compute_purchase_total(5000, 3) == 15000

    purchases = [
        {"payment_method": "CASH", "total_paise": 10000},
        {"payment_method": "GPAY", "total_paise": 10000},
        {"payment_method": "CASH", "total_paise": 9000},
    ]
    summary = compute_daily_summary(purchases)
    assert summary == {
        "total": 29000,
        "cash": 19000,
        "gpay": 10000,
        "count": 3,
    }


def test_mandatory_srs_fixture_7_2():
    # Opening cash 5000, opening paid 1000, cash sales 5000, GPay sales 3000, closing paid 2000
    purchases = [
        {"payment_method": "CASH", "total_paise": 500000},
        {"payment_method": "GPAY", "total_paise": 300000},
    ]
    res = compute_reconciliation(
        purchases,
        opening_cash_paise=500000,
        opening_cash_paid_paise=100000,
        closing_cash_paid_paise=200000,
    )
    assert res["totals"] == {
        "opening_balance": 400000,  # ₹4,000
        "sale": 800000,             # ₹8,000
        "cash_sales": 500000,       # ₹5,000
        "gpay": 300000,             # ₹3,000
        "cash": 900000,             # ₹9,000
        "total": 1200000,           # ₹12,000
        "closing_balance": 700000,  # ₹7,000
    }


def test_four_optional_payment_combinations():
    purchases = [
        {"payment_method": "CASH", "total_paise": 200000},  # ₹2,000
        {"payment_method": "GPAY", "total_paise": 100000},  # ₹1,000
    ]

    # 1. No payment at either time
    none_paid = compute_reconciliation(purchases, 300000, None, None)
    assert none_paid["totals"]["opening_balance"] == 300000
    assert none_paid["totals"]["cash"] == 500000
    assert none_paid["totals"]["total"] == 600000
    assert none_paid["totals"]["closing_balance"] == 500000

    # 2. Opening payment only
    open_only = compute_reconciliation(purchases, 300000, 50000, None)
    assert open_only["totals"]["opening_balance"] == 250000
    assert open_only["totals"]["cash"] == 450000
    assert open_only["totals"]["closing_balance"] == 450000

    # 3. Closing payment only
    close_only = compute_reconciliation(purchases, 300000, None, 150000)
    assert close_only["totals"]["opening_balance"] == 300000
    assert close_only["totals"]["cash"] == 500000
    assert close_only["totals"]["closing_balance"] == 350000

    # 4. Both payments
    both = compute_reconciliation(purchases, 300000, 50000, 150000)
    assert both["totals"]["opening_balance"] == 250000
    assert both["totals"]["cash"] == 450000
    assert both["totals"]["closing_balance"] == 300000


def test_reconciliation_validation_failures():
    purchases = [{"payment_method": "CASH", "total_paise": 200000}]

    # Opening cash 0 is allowed
    zero_open = compute_reconciliation(purchases, 0, None, None)
    assert zero_open["totals"]["opening_balance"] == 0
    assert zero_open["totals"]["cash"] == 200000

    # Opening paid > opening cash
    with pytest.raises(ApiError) as exc1:
        compute_reconciliation(purchases, 100000, 150000, None)
    assert exc1.value.code == "OPENING_PAID_EXCEEDS_CASH"

    # Closing paid > cash (opening_balance 1000 + cash_sales 2000 = 3000; try 3500)
    with pytest.raises(ApiError) as exc2:
        compute_reconciliation(purchases, 100000, None, 350000)
    assert exc2.value.code == "CLOSING_PAID_EXCEEDS_CASH"

    # Missing opening cash
    with pytest.raises(ApiError) as exc3:
        parse_reconciliation_inputs({"opening_cash": ""})
    assert exc3.value.code == "OPENING_CASH_REQUIRED"

    # Negative opening cash
    with pytest.raises(ApiError):
        parse_reconciliation_inputs({"opening_cash": "-10"})

    # Negative optional payment
    with pytest.raises(ApiError):
        parse_reconciliation_inputs({"opening_cash": "100", "closing_cash_paid": "-5"})
