from conftest import TODAY


def test_default_month_is_the_calendar_month(priya):
    priya.spend(100, "2026-12-01"); priya.spend(50, "2026-12-26"); priya.spend(999, "2026-11-30")
    cal = priya.calendar()
    assert (cal["month"], cal["start"], cal["end"]) == ("2026-12", "2026-12-01", "2026-12-31")
    assert cal["spent"] == 150
    assert [d["date"] for d in cal["days"]] == ["2026-12-01", "2026-12-26"]


def test_every_screen_follows_payday(priya):
    priya.put("/profile", {"month_start_day": 10})
    priya.spend(1, "2026-12-09"); priya.spend(20, "2026-12-10"); priya.spend(300, "2027-01-09")
    priya.spend(4000, "2027-01-10")
    cal = priya.calendar()
    assert (cal["start"], cal["end"], cal["spent"]) == ("2026-12-10", "2027-01-09", 320)
    assert priya.get("/charts/summary", month="2026-12")["expense"] == 320
    assert priya.get("/charts/category-breakdown", month="2026-12")["amounts"] == [320]
    assert len(priya.get("/transactions", month="2026-12")) == 2
    daily = priya.get("/charts/daily-spend", month="2026-12")
    assert daily["labels"][0] == "10" and daily["labels"][-1] == "9" and sum(daily["amounts"]) == 320
    assert priya.get("/charts/monthly-trend", months=2, today=TODAY)["expense"] == [1, 320]
    assert priya.get("/insights/month-projection", today=TODAY)["spent_so_far"] == 320
    budget = priya.post("/budgets", {"category_id": priya.cats["Food & Drink"], "month": "2026-12", "amount": 1000}, 201)
    assert budget["spent"] == 320


def test_before_payday_it_is_still_last_month(priya):
    priya.put("/profile", {"month_start_day": 30})
    assert priya.calendar(today="2026-12-29")["month"] == "2026-11"
    assert priya.calendar(today="2026-12-30")["month"] == "2026-12"


def test_daily_amount_counts_today_and_holds_back_bills(priya):
    priya.put("/profile/planned-income", {"month": "2026-12", "amount": 31000}, 204)
    priya.spend(1000, "2026-12-05")
    cal = priya.calendar()
    assert (cal["left"], cal["days_left"], cal["per_day"]) == (30000, 6, 5000)
    priya.post("/bills", {"name": "Rent", "amount": 18000, "category_id": priya.cats["Housing & Bills"],
                          "first_due": "2026-12-28"}, 201)
    cal = priya.calendar()
    assert (cal["bills_due"], cal["per_day"]) == (18000, 2000)


def test_planned_income_carries_forward_until_changed(priya):
    priya.put("/profile/planned-income", {"month": "2026-10", "amount": 50000}, 204)
    assert priya.calendar()["planned_income"] == 50000
    priya.put("/profile/planned-income", {"month": "2026-12", "amount": 60000}, 204)
    assert priya.calendar()["planned_income"] == 60000
    assert priya.calendar(month="2026-11")["planned_income"] == 50000
    priya.put("/profile/planned-income", {"month": "2026-12", "amount": 0}, 204)
    assert priya.calendar()["planned_income"] is None


def test_past_month_has_no_daily_amount(priya):
    priya.spend(5000, "2026-11-03", "Salary", kind="income")
    cal = priya.calendar(month="2026-11")
    assert cal["left"] == 5000 and cal["per_day"] is None and cal["days_left"] == 0


def test_long_budget_shows_in_every_month_it_covers(priya):
    food = priya.cats["Food & Drink"]
    priya.spend(700, "2026-11-20")
    priya.post("/budgets", {"category_id": food, "month": "2026-11", "amount": 9000, "period_months": 3}, 201)
    assert [b["spent"] for b in priya.get("/budgets", month="2027-01")] == [700]
    assert priya.get("/budgets", month="2027-02") == []
    priya.post("/budgets", {"category_id": food, "month": "2026-12", "amount": 1}, 409)


def test_copy_last_months_budgets(priya):
    for cat, amount in (("Food & Drink", 5000), ("Transport", 2000)):
        priya.post("/budgets", {"category_id": priya.cats[cat], "month": "2026-11", "amount": amount}, 201)
    priya.post("/budgets", {"category_id": priya.cats["Transport"], "month": "2026-12", "amount": 3000}, 201)
    assert priya.post("/budgets/copy", {"month": "2026-12"})["copied"] == 1
    assert {b["category_name"]: b["limit_amount"] for b in priya.get("/budgets", month="2026-12")} == {
        "Food & Drink": 5000, "Transport": 3000}


def test_unusual_spending_and_goal_estimate(priya):
    for month in ("09", "10", "11"):
        priya.spend(1000, f"2026-{month}-15"); priya.spend(2000, f"2026-{month}-16", "Savings")
    priya.spend(2000, "2026-12-15")
    flags = priya.get("/insights/anomalies", today=TODAY)
    assert [(f["category"], f["ratio"]) for f in flags] == [("Food & Drink", 2.0)]
    priya.post("/goals", {"name": "Goa", "target_amount": 6000}, 201)
    [goal] = priya.get("/insights/goal-projections", today=TODAY)
    assert goal["estimated_completion"] == "2027-03"


def test_bad_dates_and_start_days_are_refused(priya):
    priya.spend(10, "2026-02-31", status=422)
    priya.put("/profile", {"month_start_day": 0}, 422)
    priya.put("/profile", {"month_start_day": 32}, 422)
    priya.get("/charts/calendar", 422, month="2026-13")


def test_paise_are_exact(priya):
    for amount in (196311.31, 0.1, 0.2):
        priya.spend(amount, "2026-12-02")
    assert priya.calendar()["spent"] == 196311.61
    assert 196311.31 in [t["amount"] for t in priya.get("/transactions")]
