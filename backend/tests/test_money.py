import pytest

from app.errors import ApiError
from app.services.money import (
    MAX_CASH_PAISE,
    MAX_PRICE_PAISE,
    format_paise_inr,
    parse_quantity,
    parse_rupees_to_paise,
)


def test_parse_rupees_valid():
    assert parse_rupees_to_paise("50") == 5000
    assert parse_rupees_to_paise("50.25") == 5025
    assert parse_rupees_to_paise("0.5") == 50
    assert parse_rupees_to_paise(100) == 10000
    assert parse_rupees_to_paise(" 12.00 ") == 1200
    assert parse_rupees_to_paise("0", allow_zero=True) == 0
    assert parse_rupees_to_paise("100000", max_paise=MAX_PRICE_PAISE) == 10_000_000


@pytest.mark.parametrize(
    "bad",
    [None, "", "   ", True, False, "abc", "NaN", "Infinity", "-1", "-0.01", "10.123", "100000.01"],
)
def test_parse_rupees_invalid(bad):
    with pytest.raises(ApiError) as exc:
        parse_rupees_to_paise(bad, allow_zero=True, max_paise=MAX_PRICE_PAISE)
    assert exc.value.status_code == 400


def test_parse_rupees_zero_disallowed_by_default():
    with pytest.raises(ApiError) as exc:
        parse_rupees_to_paise("0")
    assert exc.value.code == "PRICE_INVALID"
    assert exc.value.message == "Please enter a amount greater than zero." or "greater than zero" in exc.value.message


def test_parse_rupees_cash_max_limit():
    assert parse_rupees_to_paise("10000000", allow_zero=True, max_paise=MAX_CASH_PAISE) == MAX_CASH_PAISE
    with pytest.raises(ApiError):
        parse_rupees_to_paise("10000000.01", allow_zero=True, max_paise=MAX_CASH_PAISE)


def test_parse_quantity_valid_and_invalid():
    assert parse_quantity(1) == 1
    assert parse_quantity("1") == 1
    assert parse_quantity(9999) == 9999
    assert parse_quantity(" 42 ") == 42

    for bad in [None, "", "0", 0, -1, 10000, 1.5, "1.5", True, False, "abc"]:
        with pytest.raises(ApiError) as exc:
            parse_quantity(bad)
        assert exc.value.code == "QUANTITY_INVALID"
        assert exc.value.status_code == 400


def test_format_paise_inr():
    assert format_paise_inr(0) == "₹0"
    assert format_paise_inr(5000) == "₹50"
    assert format_paise_inr(500000) == "₹5,000"
    assert format_paise_inr(10000000) == "₹1,00,000"
    assert format_paise_inr(12345650) == "₹1,23,456.50"
    assert format_paise_inr(5) == "₹0.05"
    assert format_paise_inr(1000000000) == "₹1,00,00,000"
