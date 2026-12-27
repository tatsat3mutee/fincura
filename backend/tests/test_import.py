import pytest

from services.categorizer import clean_note

CSV = """Transaction Date,Description,Withdrawal,Deposit,Balance
05/12/2026,UPI/DR/111629929187/ZEPTO MARKETPLACE/HDFC/zepto@ybl,372.00,,82905.48
05/12/2026,UPI/DR/612144659836/SAURABH KUMAR/SBIN/paid,500.00,,82405.48
06/12/2026,SALARY CREDIT NOV,,52000.00,134405.48
07/12/2026,UPI-SWIGGY-swiggy@axb-UTIB0000100-6129-FOOD,220.00,,134185.48
07/12/2026,UPI/DR/61214/CHAI POINT/HDFC,20.00,,134165.48
07/12/2026,UPI/DR/61215/CHAI POINT/HDFC,20.00,,134145.48
"""


def preview(p, text=CSV):
    return p.call("POST", "/import/preview", 200, files={"file": ("s.csv", text.encode())})


def names(p, rows):
    by_id = {v: k for k, v in p.cats.items()}
    return [(r["note"], by_id[r["category_id"]]) for r in rows]


def keep(rows):
    return [{k: r[k] for k in ("txn_date", "type", "amount", "note", "category_id")} for r in rows]


def test_each_row_gets_its_own_category(priya):
    assert names(priya, preview(priya)) == [
        ("Zepto Marketplace", "Groceries"), ("Saurabh Kumar", "Other"), ("SALARY CREDIT NOV", "Salary"),
        ("Swiggy", "Food & Drink"), ("Chai Point", "Food & Drink"), ("Chai Point", "Food & Drink"),
    ]


def test_it_learns_from_past_choices(priya):
    priya.spend(500, "2026-11-05", "Family", note="Saurabh Kumar")
    row = preview(priya)[1]
    assert row["category_id"] == priya.cats["Family"] and row["category_from"] == "you"


def test_same_statement_twice_is_flagged(priya):
    rows = preview(priya)
    assert not any(r["repeat"] for r in rows)
    assert priya.post("/import/confirm", {"rows": keep(rows)})["imported"] == 6
    assert all(r["repeat"] for r in preview(priya))


def test_two_equal_chais_with_one_already_added(priya):
    priya.spend(20, "2026-12-07")
    assert [r["repeat"] for r in preview(priya)] == [False, False, False, False, True, False]


def test_one_bad_row_saves_nothing(priya, arjun):
    rows = keep(preview(priya))
    mine = arjun.post("/categories", {"name": "Drone parts"}, 201)
    rows[3]["category_id"] = mine["id"]
    priya.post("/import/confirm", {"rows": rows}, 409)
    assert priya.get("/transactions") == []


def test_imported_entries_stay_personal(priya):
    priya.post("/household", {"name": "Home"}, 201)
    priya.post("/import/confirm", {"rows": keep(preview(priya))})
    assert priya.get("/transactions", scope="home") == []


@pytest.mark.parametrize("raw,clean", [
    ("UPI/P2M/433112345678/BLINKIT/Payment from PhonePe/YES BANK", "Blinkit"),
    ("POS 416021XXXXXX1234 DMART MUMBAI", "Dmart Mumbai"),
    ("UPI/DR/612144659836", "UPI/DR/612144659836"),
    ("Lunch with team", "Lunch with team"),
    ("nan", ""),
    ("", ""),
])
def test_clean_note(raw, clean):
    assert clean_note(raw) == clean


@pytest.mark.parametrize("note,name", [
    ("auto", "Transport"), ("chai", "Food & Drink"), ("milk", "Groceries"), ("maid", "Housing & Bills"),
    ("Zepto", "Groceries"), ("something odd", "Other"), ("biryani with team", "Food & Drink"),
])
def test_typed_lines_get_a_category(priya, note, name):
    assert priya.get("/categories/suggest", note=note)["category_id"] == priya.cats[name]


def test_typed_lines_remember_corrections(priya):
    priya.spend(500, "2026-11-05", "Family", note="Chai")
    assert priya.get("/categories/suggest", note="chai") == {"category_id": priya.cats["Family"], "category_from": "you"}
