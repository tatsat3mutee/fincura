import io

import pandas as pd
import pytest

from services.bank_parser import parse_bank_statement

SBI = """Value Date,Post Date,Details,Ref No,Debit,Credit,Balance
01/05/2026,01/05/2026,UPI/DR/111629929187/SAGARS,-,"280.00",-,"1,96,311.31"
01/05/2026,01/05/2026,UPI/DR/612144659836/SAURABH,-,"10,819.83",-,"1,85,491.48"
03/05/2026,03/05/2026,UPI/CR/648961689832/GAURAV,-,-,"6,304.67","1,89,210.15"
"""
GENERIC = """Transaction Date,Description,Withdrawal,Deposit,Balance
01/05/2026,Netflix Subscription,199.00,,82905.48
03/05/2026,Salary Credit,,52000.00,134905.48
"""


def read(content, name):
    return [(r["txn_date"], r["type"], r["amount"]) for r in parse_bank_statement(content, name)]


def test_sbi_csv_with_indian_commas():
    assert read(SBI.encode(), "sbi.csv") == [
        ("2026-05-01", "expense", 280.0), ("2026-05-01", "expense", 10819.83), ("2026-05-03", "income", 6304.67)]


def test_generic_csv():
    assert read(GENERIC.encode(), "x.csv") == [("2026-05-01", "expense", 199.0), ("2026-05-03", "income", 52000.0)]


def test_hdfc_xlsx():
    buf = io.BytesIO()
    pd.DataFrame({
        "Date": ["01/05/2026", "02/05/2026"], "Narration": ["Swiggy Order", "Salary May"],
        "Chq/Ref Number": ["A1", "A2"], "Debit Amount": [727.0, None], "Credit Amount": [None, 52000.0],
    }).to_excel(buf, index=False)
    assert read(buf.getvalue(), "hdfc.xlsx") == [("2026-05-01", "expense", 727.0), ("2026-05-02", "income", 52000.0)]


@pytest.mark.parametrize("name", ["bad.pdf", "bad.xls", "bad.xlsx"])
def test_unreadable_files_say_so(name):
    with pytest.raises(ValueError):
        parse_bank_statement(b"not a real file", name)


def test_details_before_the_header_and_debit_amount_columns():
    text = "HDFC BANK Ltd\nAccount holder,PRIYA S\n\nDate,Narration,Value Date,Debit Amount,Credit Amount,Closing Balance\n" \
           "01/12/26,UPI-SWIGGY,01/12/26,250.00,,100.00\n02/12/26,SALARY,02/12/26,,\"52,000.00\",52100.00\n"
    assert read(text.encode(), "x.csv") == [("2026-12-01", "expense", 250.0), ("2026-12-02", "income", 52000.0)]
    assert parse_bank_statement(text.encode(), "x.csv")[0]["note"] == "UPI-SWIGGY"


@pytest.mark.parametrize("text", [
    "Txn Date,Description,Amount,Dr / Cr,Balance\n05-Dec-2026,Uber,310.50,DR,10\n06-Dec-2026,Refund,99,CR,10\n",
    "Date,Description,Amount\n05-Dec-2026,Uber,310.50 Dr\n06-Dec-2026,Refund,99.00 Cr\n",
    "Date;Details;Amount\n05-Dec-2026;Uber;-310.50\n06-Dec-2026;Refund;99.00\n",
])
def test_single_amount_column(text):
    assert read(text.encode(), "k.csv") == [("2026-12-05", "expense", 310.5), ("2026-12-06", "income", 99.0)]


def test_excel_dates():
    buf = io.BytesIO()
    pd.DataFrame({"Transaction Date": pd.to_datetime(["2026-12-05"]), "Transaction Remarks": ["Rent"],
                  "Withdrawal Amount (INR )": [18000], "Deposit Amount (INR )": [0]}).to_excel(buf, index=False)
    assert read(buf.getvalue(), "icici.xlsx") == [("2026-12-05", "expense", 18000.0)]


def test_locked_workbook_asks_for_the_password():
    from msoffcrypto.format.ooxml import OOXMLFile
    plain, locked = io.BytesIO(), io.BytesIO()
    pd.DataFrame({"Date": ["01/05/2026"], "Details": ["x"], "Debit": [5.0], "Credit": [None]}).to_excel(plain, index=False)
    OOXMLFile(plain).encrypt("sesame", locked)
    for password, message in ((None, "password_required"), ("wrong", "wrong_password")):
        with pytest.raises(PermissionError, match=message):
            parse_bank_statement(locked.getvalue(), "s.xlsx", password)
    assert len(parse_bank_statement(locked.getvalue(), "s.xlsx", "sesame")) == 1


def test_pdf_table_carries_on_over_a_page():
    from weasyprint import HTML
    row = "<tr><td>0{}/12/2026</td><td>Swiggy order {}</td><td>{}</td><td>{}</td><td>1.00</td></tr>"
    head = "<tr><td>Date</td><td>Description</td><td>Debit</td><td>Credit</td><td>Balance</td></tr>"
    html = "<style>td{border:1px solid;padding:4px}</style><p>Bank of Testing</p><table>" + head \
        + row.format(1, 1, "10.00", "") + "</table><table style='page-break-before:always'>" \
        + row.format(2, 2, "", "20.00") + "</table>"
    assert read(HTML(string=html).write_pdf(), "s.pdf") == [
        ("2026-12-01", "expense", 10.0), ("2026-12-02", "income", 20.0)]
