"""Runs the real app in-process on a fresh database for every test.

Default is a temporary SQLite file. To check Postgres, which production uses:
    TEST_DATABASE_URL=postgresql://user:pass@localhost/fincura_test pytest
The Postgres database is wiped before each test, so point it at an empty one.
"""
import asyncio
import os

os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", "")
os.environ.pop("RESEND_API_KEY", None)
os.environ["SECRET_KEY"] = "only-for-tests"

import pytest
from fastapi.testclient import TestClient

from auth import passwords
from database import db
from main import app
from routers import auth as auth_router

auth_router._limiter.enabled = False
TODAY = "2026-12-26"


async def _wipe_postgres():
    import asyncpg
    conn = await asyncpg.connect(os.environ["DATABASE_URL"])
    await conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
    await conn.close()


@pytest.fixture(autouse=True)
def fresh_database(tmp_path, monkeypatch):
    # Real bcrypt takes a quarter second per call; one test below covers it
    real = passwords.bcrypt.gensalt
    monkeypatch.setattr(passwords.bcrypt, "gensalt", lambda rounds=12: real(4))
    if db.IS_POSTGRES:
        asyncio.run(_wipe_postgres())
    else:
        monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")


@pytest.fixture
def app_client():
    with TestClient(app) as client:
        yield client


class Person:
    """One signed-in user. p.get('/x') fails the test unless the status is as expected."""

    def __init__(self, client, name):
        self.client, self.name = client, name
        self.email = f"{name.lower()}@example.com"
        res = client.post("/api/auth/register", json={
            "name": name, "email": self.email, "password": "correct horse", "consent": True,
        })
        assert res.status_code == 201, res.text
        self.id = res.json()["user"]["id"]
        self.headers = {"Authorization": "Bearer " + res.json()["access_token"]}
        self.cats = {c["name"]: c["id"] for c in self.get("/categories")}

    def call(self, method, path, status, **kw):
        res = self.client.request(method, "/api" + path, headers=self.headers, **kw)
        assert res.status_code == status, f"{method} {path}: {res.status_code} {res.text}"
        return res.json() if res.content and "json" in res.headers.get("content-type", "") else res

    def get(self, path, status=200, **params):
        return self.call("GET", path, status, params=params)

    def post(self, path, body=None, status=200):
        return self.call("POST", path, status, json=body or {})

    def put(self, path, body=None, status=200):
        return self.call("PUT", path, status, json=body or {})

    def delete(self, path, status=204, **params):
        return self.call("DELETE", path, status, params=params)

    def spend(self, amount, day, category="Food & Drink", shared=False, kind="expense", note=None, status=201):
        return self.post("/transactions", {
            "type": kind, "amount": amount, "category_id": self.cats[category], "txn_date": day,
            "note": note, "visibility": "shared" if shared else "personal",
        }, status)

    def calendar(self, today=TODAY, **params):
        return self.get("/charts/calendar", today=today, **params)


@pytest.fixture
def person(app_client):
    return lambda name: Person(app_client, name)


@pytest.fixture
def priya(person):
    return person("Priya")


@pytest.fixture
def arjun(person):
    return person("Arjun")
