"""
Bank statement parser.
Supports CSV, XLSX, XLS, and PDF. Columns are recognised by their headings, so there is
no separate code per bank.
All parsers return a list of dicts with keys:
    txn_date (YYYY-MM-DD), type (income|expense), amount (float), note (str)
"""
import csv
import io
import re
from datetime import date, datetime
from typing import Any

import pandas as pd

_DATE_FORMATS = (
    "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%d-%m-%y", "%d.%m.%Y", "%Y-%m-%d", "%m/%d/%Y",
    "%d %b %Y", "%d %B %Y", "%d-%b-%Y", "%d-%b-%y", "%d/%b/%Y", "%d %b %y",
)


def _parse_date(value: Any) -> str | None:
    """Try the formats Indian banks use and return YYYY-MM-DD or None."""
    if value is None or pd.isna(value):
        return None
    if isinstance(value, (datetime, date)):
        return value.strftime("%Y-%m-%d")
    text = re.sub(r"[ T]\d{1,2}:\d{2}.*$", "", str(value).strip())
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return None


def _to_float(value: Any) -> float | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = re.sub(r"(?i)₹|rs\.?|inr|\(?[cd]r\.?\)?|[,\s]", "", str(value))
    try:
        number = float(text)
        return None if pd.isna(number) else number
    except ValueError:
        return None


# ── One reader for every table, whichever bank or file type it came from ──────

def _columns(header: list) -> dict[str, int | None] | None:
    """Work out which column is which, or None if this row is not a header."""
    cells = [re.sub(r"\s+", " ", str(h if h is not None else "").lower()).strip() for h in header]

    def first(test) -> int | None:
        return next((i for i, h in enumerate(cells) if h and test(h)), None)

    kind = first(lambda h: re.fullmatch(
        r"(dr|cr|debit|credit)\.? ?/ ?(dr|cr|debit|credit)\.?|(transaction |txn )?type", h))
    others = lambda h: cells.index(h) != kind and "balance" not in h
    found = {
        "date": first(lambda h: re.search(r"(tran|txn|transaction|post)\w* date", h)),
        "kind": kind,
        "debit": first(lambda h: others(h) and (h in ("dr", "dr.") or "debit" in h or "withdrawal" in h)),
        "credit": first(lambda h: others(h) and (h in ("cr", "cr.") or "credit" in h or "deposit" in h)),
        "note": first(lambda h: re.search(r"narration|particular|description|remark|details|^note", h)),
    }
    if found["date"] is None:
        found["date"] = first(lambda h: "date" in h)
    found["amount"] = first(lambda h: "amount" in h and others(h)
                            and cells.index(h) not in (found["debit"], found["credit"]))
    money = (found["debit"], found["credit"], found["amount"])
    return found if found["date"] is not None and any(m is not None for m in money) else None


def _rows_from_table(table: list[list]) -> list[dict]:
    """Bank files often start with the account holder's details, so look for the header first."""
    for start, header in enumerate(table[:60]):
        col = _columns(header)
        if col:
            break
    else:
        return []

    def cell(row, name):
        i = col[name]
        return row[i] if i is not None and i < len(row) else None

    out = []
    for row in table[start + 1:]:
        day = _parse_date(cell(row, "date"))
        if not day:
            continue
        note = cell(row, "note")
        note = "" if note is None or pd.isna(note) else re.sub(r"\s+", " ", str(note)).strip()[:500]
        entries = []
        if col["debit"] is not None or col["credit"] is not None:
            entries = [("income", _to_float(cell(row, "credit"))), ("expense", _to_float(cell(row, "debit")))]
        else:
            amount = _to_float(cell(row, "amount"))
            mark = str(cell(row, "kind") or "").strip().lower() or str(cell(row, "amount") or "").lower()
            if amount:
                if re.match(r"d", mark) or re.search(r"dr\b", mark):
                    kind = "expense"
                elif re.match(r"c", mark) or re.search(r"cr\b", mark):
                    kind = "income"
                else:
                    kind = "expense" if amount < 0 else "income"
                entries = [(kind, abs(amount))]
        out += [
            {"txn_date": day, "type": kind, "amount": amount, "note": note}
            for kind, amount in entries if amount and amount > 0
        ]
    return out


def _unlock(content: bytes, password: str | None) -> bytes:
    """Return a readable workbook, or ask for the password."""
    import msoffcrypto
    try:
        office = msoffcrypto.OfficeFile(io.BytesIO(content))
        locked = office.is_encrypted()
    except Exception:
        return content  # not an Office container; let the reader report it
    if not locked:
        return content
    if not password:
        raise PermissionError("password_required")
    out = io.BytesIO()
    try:
        office.load_key(password=password)
        office.decrypt(out)
    except Exception as e:
        raise PermissionError("wrong_password") from e
    return out.getvalue()


def _read_table(content: bytes, filename: str, password: str | None) -> list[list]:
    name = filename.lower()
    if name.endswith((".xlsx", ".xls")):
        content = _unlock(content, password)
        engine = "openpyxl" if content[:2] == b"PK" else "xlrd"
        frame = pd.read_excel(io.BytesIO(content), engine=engine, header=None)
        return frame.values.tolist()
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("latin-1")
    sample = "\n".join(text.splitlines()[:40])
    delimiter = max((",", "\t", ";", "|"), key=sample.count)
    return list(csv.reader(io.StringIO(text), delimiter=delimiter))


def parse_bank_csv(content: bytes, filename: str = "", password: str | None = None) -> list[dict]:
    """Parse a CSV, XLSX or XLS statement.

    Raises ValueError for unreadable files, and PermissionError with
    "password_required" or "wrong_password" for locked ones.
    """
    try:
        return _rows_from_table(_read_table(content, filename, password))
    except PermissionError:
        raise
    except Exception as e:
        raise ValueError("We could not read this file. Download it from your bank again and retry.") from e


# ── PDF Parsing ───────────────────────────────────────────────────────────────

def _parse_pdf_tables(tables: list) -> list[dict]:
    """A table that carries on over
    a page without repeating its header is read with the previous page's header."""
    rows: list[dict] = []
    header = None
    for table in tables:
        if not table:
            continue
        own = next((r for r in table[:60] if _columns(r)), None)
        if own:
            header = own
            rows += _rows_from_table(table)
        elif header and len(table[0]) == len(header):
            rows += _rows_from_table([header, *table])
    return rows


def parse_bank_pdf(content: bytes, filename: str = "", password: str | None = None) -> list[dict]:
    """
    Parse a bank statement PDF and return normalised transaction rows.
    Raises ValueError on unreadable files.
    Raises PermissionError if file is password-protected and no/wrong password given.
    """
    import pdfplumber

    try:
        pdf = pdfplumber.open(io.BytesIO(content), password=password)
    except Exception as e:
        err_str = repr(e).lower() + repr(e.__context__).lower()
        if "password" in err_str or "encrypted" in err_str:
            if password:
                raise PermissionError("wrong_password") from e
            raise PermissionError("password_required") from e
        raise ValueError("We could not read this PDF. Download it from your bank again and retry.") from e

    tables: list = []
    try:
        for page in pdf.pages:
            tables.extend(page.extract_tables())
            page.close()  # long statements otherwise hold every page in memory
    finally:
        pdf.close()

    if not tables:
        raise ValueError("No transaction table found in this PDF. If it is a scan, download the original from your bank.")
    return _parse_pdf_tables(tables)


# ── Unified entry point ──────────────────────────────────────────────────────

def parse_bank_statement(content: bytes, filename: str = "", password: str | None = None) -> list[dict]:
    """
    Parse any supported bank statement format (CSV, XLSX, XLS, PDF).
    Returns normalised transaction rows.
    Raises ValueError for unreadable files, PermissionError for encrypted files.
    """
    fname = filename.lower()
    if fname.endswith(".pdf"):
        return parse_bank_pdf(content, filename, password)
    return parse_bank_csv(content, filename, password)
