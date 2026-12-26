"""
Export endpoints — CSV, JSON full data dump, PDF monthly statement.
"""
import csv
import io
import json
import os
from datetime import date, datetime

from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import StreamingResponse

from auth.jwt import get_current_user
from database import db
from schemas.models import Month
from services.months import month_days

router = APIRouter(prefix="/export", tags=["export"])


def _plain(value: str | None) -> str:
    """Stop a spreadsheet from running a note that starts like a formula."""
    value = value or ""
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


# ── CSV ───────────────────────────────────────────────────────────────────────

@router.get("/csv")
async def export_csv(
    year: int | None = Query(default=None, ge=2000, le=2100),
    current_user: dict = Depends(get_current_user),
):
    """Download all transactions as CSV, optionally filtered by year."""
    rows = await db.export_transactions(current_user["id"], year=year)
    for r in rows:
        r["note"] = _plain(r["note"])

    buf = io.StringIO()
    writer = csv.DictWriter(
        buf,
        fieldnames=["id", "type", "amount", "txn_date", "category", "category_icon", "note", "visibility"],
        extrasaction="ignore",
    )
    writer.writeheader()
    writer.writerows(rows)
    buf.seek(0)

    filename = f"fincura-transactions-{year or 'all'}.csv"
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ── JSON full export ──────────────────────────────────────────────────────────

@router.get("/json")
async def export_json(
    current_user: dict = Depends(get_current_user),
):
    """Download everything held about this person as JSON."""
    payload = {"exported_at": date.today().isoformat(), **await db.export_everything(current_user["id"])}
    body = json.dumps(payload, indent=2, default=str)
    return StreamingResponse(
        iter([body]),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="fincura-export.json"'},
    )


# ── PDF monthly statement ─────────────────────────────────────────────────────

_CURRENCY_SYMBOLS: dict[str, str] = {
    "INR": "₹", "USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥",
    "AUD": "A$", "CAD": "C$", "SGD": "S$", "AED": "د.إ",
}


@router.get("/pdf/{month}")
async def export_pdf(
    month: Month,
    current_user: dict = Depends(get_current_user),
):
    """Generate a PDF monthly statement via WeasyPrint + Jinja2."""
    try:
        from weasyprint import HTML  # type: ignore
        from jinja2 import Environment, FileSystemLoader  # type: ignore
    except ImportError:
        raise HTTPException(status_code=503, detail="PDF generation dependencies not installed")

    transactions = await db.export_transactions(current_user["id"], month=month)
    total_income = sum(r["amount"] for r in transactions if r["type"] == "income")
    total_expense = sum(r["amount"] for r in transactions if r["type"] == "expense")
    net = total_income - total_expense

    currency = current_user["currency"] or "INR"
    symbol = _CURRENCY_SYMBOLS.get(currency, currency)

    y, m = month.split("-")
    month_label = datetime(int(y), int(m), 1).strftime("%B %Y")
    days = month_days(month, current_user["month_start_day"])
    if current_user["month_start_day"] > 1:
        month_label += f" ({days[0]:%d %b} to {days[-1]:%d %b})"

    templates_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates")
    env = Environment(loader=FileSystemLoader(templates_dir), autoescape=True)
    template = env.get_template("statement.html")
    html_str = template.render(
        month_label=month_label,
        user_name=current_user["name"],
        generated_on=date.today().isoformat(),
        currency_symbol=symbol,
        total_income=total_income,
        total_expense=total_expense,
        net=net,
        transactions=transactions,
    )

    pdf_bytes = HTML(string=html_str, base_url=".").write_pdf()
    return StreamingResponse(
        iter([pdf_bytes]),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="fincura-{month}.pdf"'},
    )
