import pytest


@pytest.fixture
def home(priya, arjun):
    code = priya.post("/household", {"name": "Sharma home"}, 201)["invite_code"]
    arjun.post("/household/join", {"invite_code": code.lower()})
    return code


def test_only_shared_entries_reach_the_household(home, priya, arjun):
    priya.spend(500, "2026-12-20", shared=True, note="Vegetables")
    priya.spend(77, "2026-12-20", note="Secret gift")
    arjun.spend(300, "2026-12-20", shared=True)
    cal = arjun.calendar(scope="home")
    assert cal["spent"] == 800
    assert cal["days"][0]["by"] == {str(priya.id): 500, str(arjun.id): 300}
    assert {p["name"]: p["spent"] for p in cal["people"]} == {"Priya": 500, "Arjun": 300}
    seen = arjun.get("/transactions", scope="home")
    assert sorted((t["added_by"], t["amount"]) for t in seen) == [("Arjun", 300), ("Priya", 500)]
    assert "Secret" not in str(seen) + str(cal)
    assert arjun.get("/transactions", scope="home", q="secret") == []
    assert priya.calendar()["spent"] == 577  # her own total keeps both


def test_shared_income_is_not_shared_spending(home, priya, arjun):
    priya.spend(9000, "2026-12-20", "Salary", shared=True, kind="income")
    cal = arjun.calendar(scope="home")
    assert (cal["spent"], cal["income"], cal["left"]) == (0, 9000, None)


def test_only_the_author_can_change_an_entry(home, priya, arjun):
    t = priya.spend(500, "2026-12-20", shared=True)
    arjun.put(f"/transactions/{t['id']}", {"amount": 1}, 404)
    arjun.delete(f"/transactions/{t['id']}", 404)
    priya.put(f"/transactions/{t['id']}", {"visibility": "personal"})
    assert arjun.get("/transactions", scope="home") == []


def test_outsiders_and_former_members_see_nothing(home, priya, arjun, person):
    priya.spend(500, "2026-12-20", shared=True)
    for who in (person("Outsider"), arjun):
        if who is arjun:
            arjun.delete("/household/leave")
        who.get("/charts/calendar", 409, scope="home")
        who.get("/transactions", 409, scope="home")
        who.get("/budgets", 409, month="2026-12", scope="home")
        who.spend(1, "2026-12-20", shared=True, status=409)


def test_leaving_takes_your_entries_with_you(home, priya, arjun):
    arjun.spend(300, "2026-12-20", shared=True)
    arjun.delete("/household/leave")
    assert priya.calendar(scope="home")["spent"] == 0
    assert arjun.get("/transactions")[0]["visibility"] == "personal"


def test_removing_a_member_changes_the_code(home, priya, arjun):
    arjun.spend(300, "2026-12-20", shared=True)
    arjun.delete(f"/household/members/{priya.id}", 409)
    after = priya.delete(f"/household/members/{arjun.id}", 200)
    assert after["invite_code"] != home and len(after["members"]) == 1
    arjun.post("/household/join", {"invite_code": home}, 404)
    assert priya.get("/transactions", scope="home") == []


def test_owner_hands_over_then_leaves(home, priya, arjun):
    priya.delete("/household/leave", 409)
    arjun.post("/household/transfer", {"member_id": arjun.id}, 409)
    priya.post("/household/transfer", {"member_id": arjun.id})
    priya.delete("/household/leave")
    assert arjun.get("/household/me")["role"] == "owner"


def test_deleting_the_owners_account_keeps_the_household(home, priya, arjun):
    arjun.spend(300, "2026-12-20", shared=True); priya.spend(500, "2026-12-20", shared=True)
    priya.delete("/profile")
    assert arjun.get("/household/me")["role"] == "owner"
    assert arjun.calendar(scope="home")["spent"] == 300
    # and again for someone who was handed the household by its creator
    arjun.delete("/profile")


def test_last_person_out_deletes_it(priya):
    priya.post("/household", {"name": "Solo"}, 201)
    priya.spend(5, "2026-12-20", shared=True)
    priya.delete("/household/leave")
    priya.get("/household/me", 404)
    assert priya.get("/transactions")[0]["visibility"] == "personal"


def test_shared_budgets_count_everyone(home, priya, arjun):
    body = {"category_id": priya.cats["Groceries"], "month": "2026-12", "amount": 10000, "scope": "home"}
    b = arjun.post("/budgets", body, 201)
    priya.spend(500, "2026-12-20", "Groceries", shared=True); arjun.spend(300, "2026-12-20", "Groceries", shared=True)
    priya.spend(9, "2026-12-20", "Groceries")
    assert priya.get("/budgets", month="2026-12", scope="home")[0]["spent"] == 800
    assert priya.put(f"/budgets/{b['id']}", {"amount": 8000, "scope": "home"})["limit_amount"] == 8000
    assert priya.get("/budgets", month="2026-12") == []
    assert priya.calendar(scope="home")["left"] == 7200


def test_household_budgets_are_not_reachable_from_outside(home, priya, person):
    b = priya.post("/budgets", {"category_id": priya.cats["Groceries"], "month": "2026-12", "amount": 10, "scope": "home"}, 201)
    outsider = person("Outsider")
    outsider.post("/household", {"name": "Other"}, 201)
    outsider.put(f"/budgets/{b['id']}", {"amount": 1, "scope": "home"}, 404)
    outsider.delete(f"/budgets/{b['id']}", 404, scope="home")


def test_household_has_its_own_payday(home, priya, arjun):
    priya.put("/household", {"name": "Home", "month_start_day": 5})
    arjun.put("/household", {"name": "Mine now", "month_start_day": 9}, 409)
    assert arjun.calendar(scope="home")["start"] == "2026-12-05"
    assert arjun.calendar()["start"] == "2026-12-01"


def test_currencies_must_match(priya, arjun):
    code = priya.post("/household", {"name": "Home"}, 201)["invite_code"]
    arjun.put("/profile", {"currency": "USD"})
    assert "INR" in arjun.post("/household/join", {"invite_code": code}, 409)["detail"]
    arjun.put("/profile", {"currency": "INR"})
    arjun.post("/household/join", {"invite_code": code})
    arjun.put("/profile", {"currency": "USD"}, 409)
