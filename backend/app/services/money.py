from decimal import Decimal, InvalidOperation

from app.errors import ApiError

MAX_PRICE_PAISE = 100_000 * 100
MAX_CASH_PAISE = 10_000_000 * 100
MAX_QUANTITY = 9999


def parse_rupees_to_paise(
    raw_value,
    *,
    allow_zero: bool = False,
    max_paise: int = MAX_PRICE_PAISE,
    field_label: str = "amount",
    invalid_code: str = "PRICE_INVALID",
) -> int:
    """Parse a user-supplied rupee value using Decimal and return integer paise."""
    if raw_value is None or isinstance(raw_value, bool):
        raise ApiError(invalid_code, f"Please enter a valid {field_label}.", 400)

    text = str(raw_value).strip()
    if not text:
        raise ApiError(invalid_code, f"Please enter a valid {field_label}.", 400)

    try:
        dec = Decimal(text)
    except (InvalidOperation, ValueError):
        raise ApiError(invalid_code, f"Please enter a valid {field_label}.", 400)

    if not dec.is_finite():
        raise ApiError(invalid_code, f"Please enter a valid {field_label}.", 400)

    if dec < 0:
        raise ApiError(invalid_code, f"The {field_label} cannot be negative.", 400)

    if dec.as_tuple().exponent < -2:
        raise ApiError(
            invalid_code,
            f"The {field_label} can have at most 2 decimal places.",
            400,
        )

    paise = int((dec * 100).to_integral_value())

    if not allow_zero and paise <= 0:
        raise ApiError(
            invalid_code,
            f"Please enter a {field_label} greater than zero.",
            400,
        )

    if paise > max_paise:
        max_rupees = max_paise // 100
        raise ApiError(
            invalid_code,
            f"The {field_label} cannot exceed ₹{max_rupees:,}.",
            400,
        )

    return paise
