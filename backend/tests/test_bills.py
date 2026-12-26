import pytest


@pytest.fixture
def rent(priya):
    return priya.post("/bills", {
        "name": "Rent", "amount": 18000, "category_id": priya.cats["Housing & Bills"], "first_due": "2026-10-31",
    }, 201)["id"]


def due(p, month, today="2026-12-26"):
    return [(d["due_date"], d["paid"], d["overdue"]) for d in p.get("/bills/due", month=month, today=today)]


def test_due_on_the_31st_lands_on_the_last_day(rent, priya):
    assert due(priya, "2026-09") == []
    assert due(priya, "2026-11") == [("2026-11-30", False, True)]
    assert due(priya, "2026-12") == [("2026-12-31", False, False)]
    assert due(priya, "2027-02") == [("2027-02-28", False, False)]
    assert due(priya, "2027-03") == [("2027-03-31", False, False)]


def test_quarterly_and_ending_bills(priya):
    priya.post("/bills", {"name": "School fees", "amount": 9000, "category_id": priya.cats["Education"],
                          "every_months": 3, "first_due": "2026-06-05", "last_due": "2026-12-05"}, 201)
    months = [m for m in ("2026-08", "2026-09", "2026-10", "2026-12", "2027-03") if due(priya, m)]
    assert months == ["2026-09", "2026-12"]


def test_paying_adds_the_expense_and_undo_removes_it(rent, priya):
    pay = {"due_date": "2026-12-31", "paid_on": "2026-12-26", "amount": 18500}
    assert priya.post(f"/bills/{rent}/pay", pay)["matched_existing"] is False
    priya.post(f"/bills/{rent}/pay", pay, 409)
    assert priya.calendar()["spent"] == 18500 and priya.calendar()["bills_due"] == 0
    priya.delete(f"/bills/{rent}/pay", due_date="2026-12-31")
    assert priya.calendar()["spent"] == 0 and priya.calendar()["bills_due"] == 18000


def test_expense_already_there_is_not_counted_twice(rent, priya):
    priya.spend(18000, "2026-12-24", "Housing & Bills", note="Landlord")
    out = priya.post(f"/bills/{rent}/pay", {"due_date": "2026-12-31", "paid_on": "2026-12-26", "amount": 18000})
    assert out["matched_existing"] is True and priya.calendar()["spent"] == 18000
    priya.delete(f"/bills/{rent}/pay", due_date="2026-12-31")
    assert priya.calendar()["spent"] == 18000  # it was theirs, so undo keeps it


def test_deleting_the_expense_marks_it_unpaid(rent, priya):
    txn = priya.post(f"/bills/{rent}/pay", {"due_date": "2026-12-31", "paid_on": "2026-12-26", "amount": 18000})
    priya.delete(f"/transactions/{txn['transaction_id']}")
    assert due(priya, "2026-12") == [("2026-12-31", False, False)]


def test_stopping_a_bill_keeps_past_expenses(rent, priya):
    priya.post(f"/bills/{rent}/pay", {"due_date": "2026-12-31", "paid_on": "2026-12-26", "amount": 18000})
    priya.delete(f"/bills/{rent}")
    assert priya.calendar()["spent"] == 18000


def test_wrong_date_and_other_peoples_bills(rent, priya, arjun):
    priya.post(f"/bills/{rent}/pay", {"due_date": "2026-12-30", "paid_on": "2026-12-26", "amount": 1}, 409)
    body = {"due_date": "2026-12-31", "paid_on": "2026-12-26", "amount": 1}
    arjun.post(f"/bills/{rent}/pay", body, 404)
    arjun.delete(f"/bills/{rent}", 404)
    assert arjun.get("/bills") == []


def test_repeating_entries_are_suggested_until_they_are_a_bill(priya):
    for month in ("10", "11", "12"):
        priya.spend(649, f"2026-{month}-07", "Entertainment", note="Netflix")
    [found] = priya.get("/recurring/detect", today="2026-12-26")
    assert (found["amount"], found["pattern"]) == (649, "monthly")
    priya.post("/bills", {"name": "Netflix", "amount": 649, "category_id": priya.cats["Entertainment"],
                          "first_due": "2027-01-07"}, 201)
    assert priya.get("/recurring/detect", today="2026-12-26") == []
