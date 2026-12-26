import re

import pytest

from auth import passwords
from services import mailer


@pytest.fixture
def inbox(monkeypatch):
    sent = []

    async def fake(to, subject, name, body, link, button, foot):
        sent.append({"to": to, "subject": subject, "token": re.search(r"token=(.+)", link)[1]})
        return True

    monkeypatch.setattr(mailer, "send", fake)
    return sent


def login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password}).status_code


def test_reset_password_works_once_and_signs_out_other_devices(priya, app_client, inbox):
    assert app_client.post("/api/auth/refresh").status_code == 200
    app_client.post("/api/auth/forgot-password", json={"email": priya.email})
    body = {"token": inbox[-1]["token"], "password": "brand new pass"}
    assert app_client.post("/api/auth/reset-password", json=body).status_code == 200
    assert app_client.post("/api/auth/reset-password", json=body).status_code == 400
    assert app_client.post("/api/auth/refresh").status_code == 401
    assert login(app_client, priya.email, "correct horse") == 401
    assert login(app_client, priya.email, "brand new pass") == 200


def test_forgot_password_does_not_reveal_accounts(priya, app_client, inbox):
    known = app_client.post("/api/auth/forgot-password", json={"email": priya.email})
    unknown = app_client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
    assert known.json() == unknown.json() and len(inbox) == 1


def test_changing_password_keeps_this_device_signed_in(priya, app_client):
    priya.put("/profile/password", {"old_password": "correct horse", "new_password": "another pass"}, 204)
    assert app_client.post("/api/auth/refresh").status_code == 200


def test_unverified_stays_unverified_after_a_restart(app_client, priya, inbox):
    import asyncio
    from database import db
    assert priya.get("/profile")["email_verified"] is False
    app_client.portal.call(db.init_db)
    assert priya.get("/profile")["email_verified"] is False
    priya.post("/auth/resend-verification")
    assert app_client.post("/api/auth/verify-email", params={"token": inbox[-1]["token"]}).status_code == 200
    assert priya.get("/profile")["email_verified"] is True


def test_consent_is_required_and_recorded(app_client, priya):
    body = {"name": "X", "email": "x@example.com", "password": "correct horse"}
    assert app_client.post("/api/auth/register", json={**body, "consent": False}).status_code == 422
    assert app_client.post("/api/auth/register", json=body).status_code == 422
    assert priya.get("/profile")["needs_consent"] is False
    assert priya.get("/export/json")["account"]["consent_version"]


def test_google_takes_over_an_unverified_account_safely(app_client, priya):
    from database import db
    app_client.portal.call(db.link_google_account, priya.id, "g-1")
    assert login(app_client, priya.email, "correct horse") == 400
    assert app_client.post("/api/auth/refresh").status_code == 401


def test_export_holds_everything_and_delete_removes_it(priya, app_client):
    priya.spend(10, "2026-12-01", note="=HYPERLINK(1)")
    priya.post("/goals", {"name": "Goa", "target_amount": 100, "saved_amount": 5}, 201)
    priya.post("/splits", {"title": "Dinner", "total_amount": 90, "members": [{"name": "Raj", "share_amount": 45}]}, 201)
    data = priya.get("/export/json")
    assert data["goals"][0]["saved_amount"] == 5 and data["splits"] and data["transactions"]
    assert "password" not in str(data).lower()
    assert "'=HYPERLINK" in priya.get("/export/csv").text
    priya.delete("/profile")
    assert login(app_client, priya.email, "correct horse") == 401


def test_pdf_statement(priya):
    priya.put("/profile", {"month_start_day": 10})
    priya.spend(10, "2026-12-12")
    assert priya.get("/export/pdf/2026-12").content[:4] == b"%PDF"


def test_goals(priya):
    g = priya.post("/goals", {"name": "Goa", "target_amount": 1000, "target_date": "2027-06-01"}, 201)
    priya.post(f"/goals/{g['id']}/deposit", {"amount": 400, "on": "2026-12-20"})
    done = priya.post(f"/goals/{g['id']}/deposit", {"amount": 5000, "on": "2026-12-21"})
    assert done["status"] == "completed" and done["saved_amount"] == 1000
    assert priya.calendar()["spent"] == 1000  # only what actually went in
    priya.post(f"/goals/{g['id']}/deposit", {"amount": 1}, 409)
    more = priya.put(f"/goals/{g['id']}", {"target_amount": 2000, "target_date": None})
    assert more["status"] == "active" and more["target_date"] is None


def test_categories_are_seeded_and_can_be_added(priya, arjun):
    assert len(priya.cats) == 20
    priya.post("/categories", {"name": "groceries"}, 409)
    pet = priya.post("/categories", {"name": "Dog", "icon": "🐕"}, 201)
    assert pet["id"] in [c["id"] for c in priya.get("/categories")]
    body = {"type": "expense", "amount": 5, "category_id": pet["id"], "txn_date": "2026-12-01"}
    priya.post("/transactions", body, 201)
    arjun.post("/transactions", body, 409)
    priya.delete("/profile")


def test_other_peoples_entries_are_out_of_reach(priya, arjun):
    t = priya.spend(10, "2026-12-01")
    arjun.get(f"/transactions/{t['id']}", 404)
    arjun.put(f"/transactions/{t['id']}", {"amount": 1}, 404)
    arjun.delete(f"/transactions/{t['id']}", 404)


def test_note_can_be_cleared(priya):
    t = priya.spend(10, "2026-12-01", note="x")
    assert priya.put(f"/transactions/{t['id']}", {"note": None})["note"] is None


def test_upi_id(priya):
    assert priya.put("/profile", {"upi_id": "priya.s@okaxis"})["upi_id"] == "priya.s@okaxis"
    priya.put("/profile", {"upi_id": "not a upi"}, 422)
    assert priya.put("/profile", {"upi_id": ""})["upi_id"] is None


def test_referrals_are_counted(priya, app_client):
    code = priya.get("/referral/code")["code"]
    app_client.post("/api/auth/register", json={"name": "F", "email": "f@example.com", "password": "correct horse",
                                                "consent": True, "ref": code})
    assert priya.get("/referral/stats")["total_referred"] == 1


def test_long_passwords_do_not_crash():
    hashed = passwords.hash_password("पासवर्ड" * 10)
    assert passwords.verify_password("पासवर्ड" * 10, hashed)


def test_production_refuses_the_default_secret(monkeypatch):
    import main
    from fastapi.testclient import TestClient
    monkeypatch.setattr(main, "_IS_PROD", True)
    monkeypatch.setenv("SECRET_KEY", "change-me-in-production")
    with pytest.raises(RuntimeError), TestClient(main.app):
        pass
