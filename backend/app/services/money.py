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
            f"The {field_label} cannot exceed {format_paise_inr(max_rupees * 100)}.",
            400,
        )

    return paise


def parse_quantity(raw_value) -> int:
    """Parse a whole-number purchase quantity between 1 and 9999."""
    if raw_value is None or isinstance(raw_value, bool):
        raise ApiError(
            "QUANTITY_INVALID",
            "Please enter a whole number quantity from 1 to 9999.",
            400,
        )

    if isinstance(raw_value, int):
        qty = raw_value
    elif isinstance(raw_value, str):
        text = raw_value.strip()
        if not text or not text.isdigit():
            raise ApiError(
                "QUANTITY_INVALID",
                "Please enter a whole number quantity from 1 to 9999.",
                400,
            )
        qty = int(text)
    else:
        raise ApiError(
            "QUANTITY_INVALID",
            "Please enter a whole number quantity from 1 to 9999.",
            400,
        )

    if qty < 1 or qty > MAX_QUANTITY:
        raise ApiError(
            "QUANTITY_INVALID",
            "Please enter a whole number quantity from 1 to 9999.",
            400,
        )

    return qty


def format_paise_inr(paise: int) -> str:
    """Format integer paise using Indian numbering system (e.g. ₹1,23,456.50 or ₹5,000)."""
    sign = "-" if paise < 0 else ""
    abs_paise = abs(int(paise))
    rupees, rem = divmod(abs_paise, 100)

    digits = str(rupees)
    if len(digits) <= 3:
        grouped = digits
    else:
        last_three = digits[-3:]
        rest = digits[:-3]
        chunks = []
        while len(rest) > 2:
            chunks.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            chunks.append(rest)
        chunks.reverse()
        grouped = f"{','.join(chunks)},{last_three}"

    if rem == 0:
        return f"{sign}₹{grouped}"
    return f"{sign}₹{grouped}.{rem:02d}"
