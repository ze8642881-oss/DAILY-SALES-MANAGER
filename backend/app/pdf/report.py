from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from app.services.money import format_paise_inr

FONTS_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FONT_REGULAR = "NotoSans"
FONT_BOLD = "NotoSans-Bold"


def ensure_fonts_registered() -> None:
    """Register bundled Noto Sans Regular and Bold fonts once."""
    registered = set(pdfmetrics.getRegisteredFontNames())
    if FONT_REGULAR not in registered:
        pdfmetrics.registerFont(
            TTFont(FONT_REGULAR, str(FONTS_DIR / "NotoSans-Regular.ttf"))
        )
    if FONT_BOLD not in registered:
        pdfmetrics.registerFont(
            TTFont(FONT_BOLD, str(FONTS_DIR / "NotoSans-Bold.ttf"))
        )


def format_date_ddmmyyyy(business_date: str) -> str:
    """Convert YYYY-MM-DD to DD-MM-YYYY."""
    parts = business_date.split("-")
    if len(parts) == 3 and len(parts[0]) == 4:
        return f"{parts[2]}-{parts[1]}-{parts[0]}"
    return business_date


def build_daily_report_pdf(
    *,
    business_date: str,
    opening_cash_paise: int,
    opening_cash_paid_paise: int | None,
    closing_cash_paid_paise: int | None,
    totals: dict,
) -> bytes:
    """Generate the single-page A4 Daily Sales Report PDF entirely in memory."""
    ensure_fonts_registered()

    buffer = BytesIO()
    page_width, page_height = A4
    margin_x = 25 * mm
    left_x = margin_x
    right_x = page_width - margin_x

    c = canvas.Canvas(buffer, pagesize=A4)
    c.setTitle(f"Daily Sales Report - {format_date_ddmmyyyy(business_date)}")

    y = page_height - 28 * mm

    # Title
    c.setFont(FONT_BOLD, 18)
    c.setFillColor(colors.HexColor("#0f172a"))
    c.drawString(left_x, y, "DAILY SALES REPORT")
    y -= 9 * mm

    # Date
    c.setFont(FONT_REGULAR, 12)
    c.setFillColor(colors.HexColor("#334155"))
    c.drawString(left_x, y, f"Date: {format_date_ddmmyyyy(business_date)}")
    y -= 6 * mm

    # Top rule
    c.setStrokeColor(colors.HexColor("#94a3b8"))
    c.setLineWidth(1)
    c.line(left_x, y, right_x, y)
    y -= 12 * mm

    def draw_section_header(title: str) -> None:
        nonlocal y
        c.setFont(FONT_BOLD, 12)
        c.setFillColor(colors.HexColor("#0f172a"))
        c.drawString(left_x, y, title)
        y -= 3 * mm
        c.setStrokeColor(colors.HexColor("#cbd5e1"))
        c.setLineWidth(0.75)
        c.line(left_x, y, right_x, y)
        y -= 8 * mm

    def draw_row(label: str, amount_paise: int, *, bold: bool = False) -> None:
        nonlocal y
        font_name = FONT_BOLD if bold else FONT_REGULAR
        c.setFont(font_name, 11.5)
        c.setFillColor(colors.HexColor("#0f172a"))
        c.drawString(left_x, y, f"{label}:")
        c.drawRightString(right_x, y, format_paise_inr(amount_paise))
        y -= 8 * mm

    # OPENING DETAILS
    draw_section_header("OPENING DETAILS")
    draw_row("Opening Cash", opening_cash_paise)
    if opening_cash_paid_paise is not None and opening_cash_paid_paise > 0:
        draw_row("Opening Cash Paid", opening_cash_paid_paise)
    draw_row("Opening Balance", totals["opening_balance"], bold=True)
    y -= 6 * mm

    # DAILY SALES
    draw_section_header("DAILY SALES")
    draw_row("Sale", totals["sale"])
    draw_row("Total", totals["total"], bold=True)
    draw_row("GPay", totals["gpay"])
    draw_row("Cash", totals["cash"], bold=True)
    y -= 6 * mm

    # CLOSING DETAILS
    draw_section_header("CLOSING DETAILS")
    if closing_cash_paid_paise is not None and closing_cash_paid_paise > 0:
        draw_row("Closing Cash Paid", closing_cash_paid_paise)
    draw_row("Closing Balance", totals["closing_balance"], bold=True)
    y -= 10 * mm

    # Footer
    c.setStrokeColor(colors.HexColor("#cbd5e1"))
    c.setLineWidth(0.75)
    c.line(left_x, y, right_x, y)
    y -= 8 * mm
    c.setFont(FONT_REGULAR, 10.5)
    c.setFillColor(colors.HexColor("#475569"))
    c.drawString(left_x, y, "End of Report.")

    c.showPage()
    c.save()

    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
