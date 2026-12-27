import logging
import os
import secrets
import string
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import date as _date, datetime, timedelta, timezone
from dateutil.relativedelta import relativedelta
from pathlib import Path

from services.months import month_bounds, month_days, month_of, shift_month

logger = logging.getLogger("fincura.db")


class Refused(Exception):
    """A rule said no. main.py turns this into a 409 with the message."""


DATABASE_URL: str = os.getenv("DATABASE_URL", "")
IS_POSTGRES: bool = DATABASE_URL.startswith("postgres")
DB_PATH = Path(__file__).parent.parent / "fincura.db"

# ── PostgreSQL support (asyncpg wrapped to look like aiosqlite) ──────────────────
if IS_POSTGRES:
    import asyncpg as _asyncpg

    _pool: "_asyncpg.Pool | None" = None

    class _PgCursor:
        """Mimics the aiosqlite cursor interface over asyncpg results."""
        def __init__(self) -> None:
            self._rows: list = []
            self.rowcount: int = 0
            self.lastrowid: int = 0

        async def fetchone(self):
            return dict(self._rows[0]) if self._rows else None

        async def fetchall(self):
            return [dict(r) for r in self._rows]

    class _PgConn:
        """Adapts an asyncpg connection to the aiosqlite cursor-based API."""
        def __init__(self, conn) -> None:
            self._conn = conn

        @staticmethod
        def _adapt(sql: str, params=()):
            """Convert ? → $N and CURRENT_TIMESTAMP → now()::text."""
            i, result = 0, []
            for c in sql:
                if c == "?":
                    i += 1
                    result.append(f"${i}")
                else:
                    result.append(c)
            pg_sql = "".join(result).replace("CURRENT_TIMESTAMP", "now()::text")
            return pg_sql, list(params)

        async def execute(self, sql: str, params=()) -> "_PgCursor":
            pg_sql, pg_params = self._adapt(sql, params)
            cursor = _PgCursor()
            s = sql.strip().upper()
            if s.startswith("SELECT"):
                cursor._rows = await self._conn.fetch(pg_sql, *pg_params)
            elif s.startswith("INSERT"):
                if "RETURNING" not in pg_sql.upper():
                    pg_sql += " RETURNING id"
                cursor.lastrowid = await self._conn.fetchval(pg_sql, *pg_params) or 0
            elif s.startswith("UPDATE") or s.startswith("DELETE"):
                status = await self._conn.execute(pg_sql, *pg_params)
                try:
                    cursor.rowcount = int(status.split()[-1])
                except Exception:
                    cursor.rowcount = 0
            else:
                await self._conn.execute(pg_sql, *pg_params)
            return cursor

        async def executemany(self, sql: str, params_list) -> None:
            pg_sql, _ = self._adapt(sql, [])
            await self._conn.executemany(pg_sql, [list(p) for p in params_list])

        async def commit(self) -> None:
            pass  # handled by the transaction() context manager

    @asynccontextmanager
    async def get_db():
        assert _pool is not None, "DB pool not initialised – call startup_db() first"
        async with _pool.acquire() as conn:
            async with conn.transaction():
                yield _PgConn(conn)

    async def startup_db() -> None:
        global _pool
        url = DATABASE_URL.replace("postgres://", "postgresql://", 1)
        _pool = await _asyncpg.create_pool(url, min_size=1, max_size=5)

    async def shutdown_db() -> None:
        if _pool:
            await _pool.close()

# ── SQLite support (local / CI) ────────────────────────────────────────────────────
else:
    import aiosqlite

    @asynccontextmanager
    async def get_db():
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            await db.execute("PRAGMA foreign_keys = ON")
            yield db

    async def startup_db() -> None:
        pass

    async def shutdown_db() -> None:
        pass


# ── Schema ─────────────────────────────────────────────────────────────────────────────

_SCHEMA_SQLITE = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    name          TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT,
    google_id     TEXT    UNIQUE,
    currency      TEXT    NOT NULL DEFAULT 'INR',
    created_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS households (
    id          INTEGER PRIMARY KEY,
    name        TEXT    NOT NULL,
    invite_code TEXT    NOT NULL UNIQUE,
    created_by  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS household_members (
    id           INTEGER PRIMARY KEY,
    household_id INTEGER NOT NULL REFERENCES households(id) ON DELETE CASCADE,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role         TEXT    NOT NULL DEFAULT 'member' CHECK(role IN ('owner','member')),
    joined_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(household_id, user_id)
);

CREATE TABLE IF NOT EXISTS categories (
    id             INTEGER PRIMARY KEY,
    user_id        INTEGER REFERENCES users(id) ON DELETE CASCADE,
    name           TEXT    NOT NULL,
    icon           TEXT    NOT NULL DEFAULT '◎',
    color          TEXT    NOT NULL DEFAULT '#1a472a',
    type           TEXT    NOT NULL DEFAULT 'both' CHECK(type IN ('expense','income','both')),
    system_default INTEGER NOT NULL DEFAULT 0,
    sort_order     INTEGER NOT NULL DEFAULT 99
);

CREATE TABLE IF NOT EXISTS transactions (
    id           INTEGER PRIMARY KEY,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    household_id INTEGER REFERENCES households(id) ON DELETE SET NULL,
    category_id  INTEGER NOT NULL REFERENCES categories(id),
    type         TEXT    NOT NULL CHECK(type IN ('expense','income')),
    amount       REAL    NOT NULL CHECK(amount > 0),
    note         TEXT,
    txn_date     TEXT    NOT NULL,
    visibility   TEXT    NOT NULL DEFAULT 'personal' CHECK(visibility IN ('personal','shared')),
    created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_txn_user_date ON transactions(user_id, txn_date DESC);
CREATE INDEX IF NOT EXISTS idx_txn_household  ON transactions(household_id, txn_date DESC);

CREATE TABLE IF NOT EXISTS budgets (
    id           INTEGER PRIMARY KEY,
    user_id      INTEGER REFERENCES users(id) ON DELETE CASCADE,
    household_id INTEGER REFERENCES households(id) ON DELETE CASCADE,
    category_id  INTEGER NOT NULL REFERENCES categories(id),
    month        TEXT    NOT NULL,
    amount       REAL    NOT NULL CHECK(amount > 0),
    created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, category_id, month),
    UNIQUE(household_id, category_id, month)
);

CREATE TABLE IF NOT EXISTS savings_goals (
    id            INTEGER PRIMARY KEY,
    user_id       INTEGER REFERENCES users(id) ON DELETE CASCADE,
    household_id  INTEGER REFERENCES households(id) ON DELETE CASCADE,
    name          TEXT    NOT NULL,
    target_amount REAL    NOT NULL CHECK(target_amount > 0),
    saved_amount  REAL    NOT NULL DEFAULT 0 CHECK(saved_amount >= 0),
    target_date   TEXT,
    icon          TEXT    NOT NULL DEFAULT '◎',
    color         TEXT    NOT NULL DEFAULT '#1a472a',
    status        TEXT    NOT NULL DEFAULT 'active' CHECK(status IN ('active','completed','paused')),
    created_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS splits (
    id           INTEGER PRIMARY KEY,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title        TEXT    NOT NULL,
    total_amount REAL    NOT NULL,
    created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS split_members (
    id           INTEGER PRIMARY KEY,
    split_id     INTEGER NOT NULL REFERENCES splits(id) ON DELETE CASCADE,
    name         TEXT    NOT NULL,
    share_amount REAL    NOT NULL,
    paid         INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS referral_codes (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    code       TEXT    NOT NULL UNIQUE,
    created_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

# PostgreSQL: SERIAL PKs + now()::text defaults
_SCHEMA_POSTGRES = (
    _SCHEMA_SQLITE
    .replace("INTEGER PRIMARY KEY", "SERIAL PRIMARY KEY")
    .replace("DEFAULT CURRENT_TIMESTAMP", "DEFAULT now()::text")
    # REAL is 4 bytes in Postgres and loses paise on larger amounts
    .replace(" REAL ", " DOUBLE PRECISION ")
)

_SCHEMA_MIGRATIONS = [
    "ALTER TABLE users ADD COLUMN google_id TEXT UNIQUE",
    "ALTER TABLE budgets ADD COLUMN period_months INTEGER NOT NULL DEFAULT 1",
    "ALTER TABLE savings_goals ADD COLUMN scheme_type TEXT",
    "ALTER TABLE savings_goals ADD COLUMN institution TEXT",
    "ALTER TABLE savings_goals ADD COLUMN scheme_notes TEXT",
    # Recurring transactions support
    "ALTER TABLE transactions ADD COLUMN is_recurring INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE transactions ADD COLUMN recurrence_rule TEXT",
    "ALTER TABLE transactions ADD COLUMN recurrence_end_date TEXT",
    # Email verification. The backfill runs only when the column is first added:
    # run on every start it would mark every unverified account as verified.
    (
        "ALTER TABLE users ADD COLUMN email_verified INTEGER NOT NULL DEFAULT 0",
        "UPDATE users SET email_verified = 1 WHERE email IS NOT NULL",
    ),
    "ALTER TABLE users ADD COLUMN verification_token TEXT",
    "ALTER TABLE users ADD COLUMN verification_token_expires TEXT",
    # Referral system
    "ALTER TABLE users ADD COLUMN referred_by TEXT",
    (
        "CREATE TABLE IF NOT EXISTS referral_codes ("
        "  id INTEGER PRIMARY KEY,"
        "  user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,"
        "  code TEXT NOT NULL UNIQUE,"
        "  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"
        ")"
    ),
    # Tax tagging for transactions
    "ALTER TABLE transactions ADD COLUMN tax_tag TEXT",
    # Salary-day month
    "ALTER TABLE users ADD COLUMN month_start_day INTEGER NOT NULL DEFAULT 1",
    "ALTER TABLE households ADD COLUMN month_start_day INTEGER NOT NULL DEFAULT 1",
    (
        "CREATE TABLE IF NOT EXISTS income_plans ("
        "  id INTEGER PRIMARY KEY,"
        "  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,"
        "  month TEXT NOT NULL,"
        "  amount REAL NOT NULL CHECK(amount >= 0),"
        "  UNIQUE(user_id, month)"
        ")",
    ),
    # Collecting money for splits
    "ALTER TABLE users ADD COLUMN upi_id TEXT",
    # Consent record, password reset, signing out other devices
    "ALTER TABLE users ADD COLUMN consent_version TEXT",
    "ALTER TABLE users ADD COLUMN consent_at TEXT",
    "ALTER TABLE users ADD COLUMN reset_token_hash TEXT",
    "ALTER TABLE users ADD COLUMN reset_token_expires TEXT",
    "ALTER TABLE users ADD COLUMN token_version INTEGER NOT NULL DEFAULT 0",
    # Bills that repeat. Deleting the expense marks the bill unpaid again.
    (
        "CREATE TABLE IF NOT EXISTS bills ("
        "  id INTEGER PRIMARY KEY,"
        "  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,"
        "  name TEXT NOT NULL,"
        "  amount REAL NOT NULL CHECK(amount > 0),"
        "  category_id INTEGER NOT NULL REFERENCES categories(id),"
        "  every_months INTEGER NOT NULL DEFAULT 1,"
        "  first_due TEXT NOT NULL,"
        "  last_due TEXT,"
        "  visibility TEXT NOT NULL DEFAULT 'personal' CHECK(visibility IN ('personal','shared')),"
        "  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"
        ")",
    ),
    (
        "CREATE TABLE IF NOT EXISTS bill_payments ("
        "  id INTEGER PRIMARY KEY,"
        "  bill_id INTEGER NOT NULL REFERENCES bills(id) ON DELETE CASCADE,"
        "  due_date TEXT NOT NULL,"
        "  transaction_id INTEGER NOT NULL REFERENCES transactions(id) ON DELETE CASCADE,"
        "  made_entry INTEGER NOT NULL DEFAULT 1,"
        "  UNIQUE(bill_id, due_date)"
        ")",
    ),
    "CREATE INDEX IF NOT EXISTS idx_bills_user ON bills(user_id)",
]

# Money columns created as 4-byte REAL on older Postgres databases
_PG_MONEY_COLUMNS = [
    ("transactions", "amount"), ("budgets", "amount"),
    ("savings_goals", "target_amount"), ("savings_goals", "saved_amount"),
    ("splits", "total_amount"), ("split_members", "share_amount"),
]

_SEED_CATEGORIES = [
    ("Groceries",          "\U0001f6d2", "#7a8b2f", "expense", 1),
    ("Food & Drink",       "\U0001f35c", "#c17f24", "expense", 1),
    ("Transport",          "\U0001f68c", "#5b7fa6", "expense", 2),
    ("Housing & Bills",    "\U0001f3e0", "#1a472a", "expense", 3),
    ("EMI & Loans",        "\U0001f3e6", "#7b5ea7", "expense", 3),
    ("Family",             "\U0001f46a", "#b5563c", "expense", 4),
    ("Health",             "\U0001f48a", "#8b5e83", "expense", 4),
    ("Shopping",           "\U0001f6cd️",  "#d4875e", "expense", 5),
    ("Entertainment",      "\U0001f3ac", "#6b8e5e", "expense", 6),
    ("Education",          "\U0001f4da", "#4a7fa5", "expense", 7),
    ("Travel",             "✈️",  "#7a9e7e", "expense", 8),
    ("Personal Care",      "\U0001fab5", "#b88db0", "expense", 9),
    ("Insurance",          "\U0001f6e1️", "#4f7c82", "expense", 9),
    ("Gifts & Donations",  "\U0001f381", "#c0724a", "expense", 10),
    ("Savings",            "\U0001f4b0", "#2e7d52", "expense", 11),
    ("Salary",             "\U0001f4bc", "#2e7d52", "income",  12),
    ("Freelance",          "\U0001f4bb", "#357abd", "income",  13),
    ("Business",           "\U0001f4c8", "#1a472a", "income",  14),
    ("Investment Returns", "\U0001f4ca", "#4a8c6a", "income",  15),
    ("Other",              "◎",  "#6b6b6b", "both",    16),
]


def _is_repeat(exc: Exception) -> bool:
    """True when a migration failed only because it has already been applied."""
    text = str(exc).lower()
    return "already exists" in text or "duplicate column" in text


async def init_db() -> None:
    if IS_POSTGRES:
        assert _pool is not None
        async with _pool.acquire() as conn:
            # Two web workers start together; let one finish before the other looks.
            await conn.execute("SELECT pg_advisory_lock(727001)")
            try:
                for stmt in [s.strip() for s in _SCHEMA_POSTGRES.split(";") if s.strip()]:
                    await conn.execute(stmt)
                for migration in _SCHEMA_MIGRATIONS:
                    await _migrate(conn.execute, migration, postgres=True)
                for table, column in _PG_MONEY_COLUMNS:
                    kind = await conn.fetchval(
                        "SELECT data_type FROM information_schema.columns"
                        " WHERE table_schema = current_schema() AND table_name = $1 AND column_name = $2",
                        table, column,
                    )
                    if kind == "real":
                        await conn.execute(
                            "ALTER TABLE " + table + " ALTER COLUMN " + column
                            + " TYPE DOUBLE PRECISION USING " + column + "::text::double precision"
                        )
            finally:
                await conn.execute("SELECT pg_advisory_unlock(727001)")
    else:
        import aiosqlite as _aio
        async with _aio.connect(DB_PATH) as db:
            await db.execute("PRAGMA foreign_keys = ON")
            await db.executescript(_SCHEMA_SQLITE)
            await db.commit()
            for migration in _SCHEMA_MIGRATIONS:
                await _migrate(db.execute, migration)
                await db.commit()


async def _migrate(execute, migration, postgres: bool = False) -> None:
    """Run one migration. In a tuple, the later statements run only if the first was new."""
    steps = migration if isinstance(migration, tuple) else (migration,)
    for sql in steps:
        if postgres:
            sql = (
                sql.replace("INTEGER PRIMARY KEY", "SERIAL PRIMARY KEY")
                .replace("CURRENT_TIMESTAMP", "now()::text")
                .replace(" REAL ", " DOUBLE PRECISION ")
            )
        try:
            await execute(sql)
        except Exception as exc:
            if not _is_repeat(exc):
                logger.error("Migration failed: %s", sql, exc_info=exc)
                raise
            return


async def seed_db() -> None:
    async with get_db() as db:
        if IS_POSTGRES:
            await db.execute("SELECT pg_advisory_xact_lock(727001)")
        cur = await db.execute("SELECT name FROM categories WHERE system_default = 1")
        have = {row["name"] for row in await cur.fetchall()}
        missing = [c for c in _SEED_CATEGORIES if c[0] not in have]
        if missing:
            await db.executemany(
                "INSERT INTO categories (user_id, name, icon, color, type, system_default, sort_order)"
                " VALUES (NULL, ?, ?, ?, ?, 1, ?)",
                missing,
            )
        await db.commit()


# ── User queries ───────────────────────────────────────────────────────────────────

def _now() -> str:
    """UTC, in the same text format the timestamp columns use for comparisons."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


async def create_user(
    name: str, email: str, password_hash: str,
    consent_version: str | None = None, referred_by: str | None = None,
) -> int:
    async with get_db() as db:
        cur = await db.execute(
            "INSERT INTO users (name, email, password_hash, consent_version, consent_at, referred_by)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (name, email, password_hash, consent_version,
             _now() if consent_version else None, referred_by),
        )
        await db.commit()
        return cur.lastrowid


async def get_user_by_email(email: str):
    async with get_db() as db:
        cur = await db.execute("SELECT * FROM users WHERE email = ?", (email,))
        return await cur.fetchone()


async def get_user_by_id(user_id: int):
    async with get_db() as db:
        cur = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        return await cur.fetchone()


async def delete_user(user_id: int) -> None:
    """Delete the account and everything in it. A household it owned passes to the next member."""
    household = await get_user_household(user_id)
    async with get_db() as db:
        if household and household["role"] == "owner":
            cur = await db.execute(
                "SELECT user_id FROM household_members WHERE household_id = ? AND user_id != ?"
                " ORDER BY joined_at, id LIMIT 1",
                (household["id"], user_id),
            )
            heir = await cur.fetchone()
            if heir:
                await _set_owner(db, household["id"], user_id, heir["user_id"])
        await db.execute("DELETE FROM users WHERE id = ?", (user_id,))
        await db.commit()


async def set_verification_token(user_id: int, token: str, expires: str) -> None:
    async with get_db() as db:
        await db.execute(
            "UPDATE users SET verification_token = ?, verification_token_expires = ? WHERE id = ?",
            (token, expires, user_id),
        )
        await db.commit()


async def verify_email_token(token: str):
    async with get_db() as db:
        cur = await db.execute(
            "SELECT * FROM users WHERE verification_token = ?"
            " AND verification_token_expires > ?",
            (token, _now()),
        )
        user = await cur.fetchone()
        if user:
            await db.execute(
                "UPDATE users SET email_verified = 1, verification_token = NULL,"
                " verification_token_expires = NULL WHERE id = ?",
                (user["id"],),
            )
            await db.commit()
        return user


async def get_user_by_google_id(google_id: str):
    async with get_db() as db:
        cur = await db.execute("SELECT * FROM users WHERE google_id = ?", (google_id,))
        return await cur.fetchone()


async def create_google_user(name: str, email: str, google_id: str) -> int:
    """Google has already checked the address, so the account starts verified."""
    async with get_db() as db:
        cur = await db.execute(
            "INSERT INTO users (name, email, password_hash, google_id, email_verified)"
            " VALUES (?, ?, NULL, ?, 1)",
            (name, email, google_id),
        )
        await db.commit()
        return cur.lastrowid


async def link_google_account(user_id: int, google_id: str) -> None:
    """Attach Google to an existing account.

    If the address was never verified, someone else may have registered it first,
    so their password and sessions stop working.
    """
    async with get_db() as db:
        await db.execute(
            "UPDATE users SET password_hash = NULL, token_version = token_version + 1"
            " WHERE id = ? AND email_verified = 0",
            (user_id,),
        )
        await db.execute(
            "UPDATE users SET google_id = ?, email_verified = 1 WHERE id = ?", (google_id, user_id)
        )
        await db.commit()


async def set_consent(user_id: int, version: str) -> None:
    async with get_db() as db:
        await db.execute(
            "UPDATE users SET consent_version = ?, consent_at = ? WHERE id = ?",
            (version, _now(), user_id),
        )
        await db.commit()


async def set_reset_token(user_id: int, token_hash: str, expires: str) -> None:
    async with get_db() as db:
        await db.execute(
            "UPDATE users SET reset_token_hash = ?, reset_token_expires = ? WHERE id = ?",
            (token_hash, expires, user_id),
        )
        await db.commit()


async def reset_password(token_hash: str, new_hash: str) -> bool:
    """Use a reset link once. It proves the address and signs out every device."""
    async with get_db() as db:
        cur = await db.execute(
            "UPDATE users SET password_hash = ?, reset_token_hash = NULL, reset_token_expires = NULL,"
            " email_verified = 1, token_version = token_version + 1"
            " WHERE reset_token_hash = ? AND reset_token_expires > ?",
            (new_hash, token_hash, _now()),
        )
        await db.commit()
        return cur.rowcount > 0


# ── Category queries ────────────────────────────────────────────────────────────────

async def get_categories(user_id: int):
    async with get_db() as db:
        cur = await db.execute(
            "SELECT * FROM categories WHERE system_default = 1 OR user_id = ? ORDER BY sort_order, id",
            (user_id,),
        )
        return await cur.fetchall()


async def _check_category(db, user_id: int, category_id: int, defaults_only: bool = False):
    cur = await db.execute(
        "SELECT id, name, system_default FROM categories"
        " WHERE id = ? AND (system_default = 1 OR user_id = ?)",
        (category_id, user_id),
    )
    row = await cur.fetchone()
    if not row:
        raise Refused("That category does not exist")
    if defaults_only and not row["system_default"]:
        raise Refused("Shared budgets can only use the built-in categories")
    return row


async def create_category(user_id: int, name: str, icon: str, color: str, kind: str):
    async with get_db() as db:
        cur = await db.execute(
            "SELECT id FROM categories WHERE LOWER(name) = LOWER(?) AND (system_default = 1 OR user_id = ?)",
            (name, user_id),
        )
        if await cur.fetchone():
            raise Refused("You already have a category with that name")
        cur = await db.execute(
            "INSERT INTO categories (user_id, name, icon, color, type, sort_order) VALUES (?, ?, ?, ?, ?, 15)",
            (user_id, name, icon, color, kind),
        )
        category_id = cur.lastrowid
        cur = await db.execute("SELECT * FROM categories WHERE id = ?", (category_id,))
        row = await cur.fetchone()
        await db.commit()
        return row


# ── Whose money ───────────────────────────────────────────────────────────────────────
# "mine" is everything a person entered. "home" is only what household members marked
# shared; the household id always comes from membership, never from the request.

_WHERE_MINE = "t.user_id = ?"
_WHERE_HOME = "t.household_id = ? AND t.visibility = 'shared'"


async def _scope(user_id: int, scope: str) -> tuple[str, int, int]:
    """(where clause, its parameter, month start day) for 'mine' or 'home'."""
    if scope == "home":
        household = await get_user_household(user_id)
        if not household:
            raise Refused("You are not in a household")
        return _WHERE_HOME, household["id"], household["month_start_day"]
    user = await get_user_by_id(user_id)
    return _WHERE_MINE, user_id, user["month_start_day"]


async def current_month(user_id: int, today: _date, scope: str = "mine") -> str:
    _, _, start_day = await _scope(user_id, scope)
    return month_of(today, start_day)


# ── Transaction queries ───────────────────────────────────────────────────────────────

_TXN_SELECT = (
    "SELECT t.*, c.name as category_name, c.icon as category_icon, c.color as category_color,"
    " u.name as added_by"
    " FROM transactions t JOIN categories c ON t.category_id = c.id"
    " JOIN users u ON u.id = t.user_id"
)


async def _household_for(db, user_id: int, visibility: str) -> int | None:
    if visibility != "shared":
        return None
    cur = await db.execute(
        "SELECT household_id FROM household_members WHERE user_id = ?", (user_id,)
    )
    row = await cur.fetchone()
    if not row:
        raise Refused("Create or join a household before sharing an entry")
    return row["household_id"]


async def _insert_transaction(
    db, user_id: int, txn_type: str, amount: float, category_id: int,
    note: str | None, txn_date: str, visibility: str = "personal", tax_tag: str | None = None,
) -> int:
    household_id = await _household_for(db, user_id, visibility)
    cur = await db.execute(
        "INSERT INTO transactions"
        " (user_id, household_id, type, amount, category_id, note, txn_date, visibility, tax_tag)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (user_id, household_id, txn_type, amount, category_id, note, txn_date, visibility, tax_tag),
    )
    return cur.lastrowid


async def create_transaction(
    user_id: int, txn_type: str, amount: float, category_id: int,
    note: str | None, txn_date: str, visibility: str = "personal",
    tax_tag: str | None = None,
) -> int:
    async with get_db() as db:
        await _check_category(db, user_id, category_id)
        txn_id = await _insert_transaction(
            db, user_id, txn_type, amount, category_id, note, txn_date, visibility, tax_tag
        )
        await db.commit()
        return txn_id


async def get_transaction(user_id: int, txn_id: int):
    async with get_db() as db:
        cur = await db.execute(_TXN_SELECT + " WHERE t.id = ? AND t.user_id = ?", (txn_id, user_id))
        return await cur.fetchone()


async def get_transactions(
    user_id: int, *,
    scope: str = "mine",
    txn_type: str | None = None,
    category_id: int | None = None,
    month: str | None = None,
    day: str | None = None,
    q: str | None = None,
    tax_tag: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    where, owner_id, start_day = await _scope(user_id, scope)
    sql = _TXN_SELECT + " WHERE " + where
    params: list = [owner_id]
    if txn_type:
        sql += " AND t.type = ?"
        params.append(txn_type)
    if category_id:
        sql += " AND t.category_id = ?"
        params.append(category_id)
    if month:
        sql += " AND t.txn_date >= ? AND t.txn_date < ?"
        params.extend(month_bounds(month, start_day))
    if day:
        sql += " AND t.txn_date = ?"
        params.append(day)
    if q:
        sql += " AND (LOWER(t.note) LIKE ? OR LOWER(c.name) LIKE ?)"
        params.extend(["%" + q.lower() + "%"] * 2)
    if tax_tag:
        sql += " AND t.tax_tag = ?"
        params.append(tax_tag)
    sql += " ORDER BY t.txn_date DESC, t.id DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    async with get_db() as db:
        cur = await db.execute(sql, params)
        return await cur.fetchall()


async def update_transaction(user_id: int, txn_id: int, data: dict) -> bool:
    """Only the person who added an entry can change it, shared or not."""
    current = await get_transaction(user_id, txn_id)
    if not current:
        return False
    merged = {**dict(current), **data}
    async with get_db() as db:
        await _check_category(db, user_id, merged["category_id"])
        household_id = await _household_for(db, user_id, merged["visibility"])
        await db.execute(
            "UPDATE transactions SET type=?, amount=?, category_id=?, note=?, txn_date=?,"
            " visibility=?, household_id=?, tax_tag=?, updated_at=CURRENT_TIMESTAMP"
            " WHERE id=? AND user_id=?",
            (
                merged["type"], merged["amount"], merged["category_id"], merged["note"],
                merged["txn_date"], merged["visibility"], household_id, merged["tax_tag"],
                txn_id, user_id,
            ),
        )
        await db.commit()
    return True


async def delete_transaction(user_id: int, txn_id: int) -> bool:
    async with get_db() as db:
        cur = await db.execute(
            "DELETE FROM transactions WHERE id = ? AND user_id = ?", (txn_id, user_id)
        )
        await db.commit()
        return cur.rowcount > 0


# ── Bank import ───────────────────────────────────────────────────────────────────────

async def get_note_categories(user_id: int):
    """How this person has filed each note before, most used last."""
    async with get_db() as db:
        cur = await db.execute(
            "SELECT note, type, category_id, COUNT(*) as uses FROM transactions"
            " WHERE user_id = ? AND note IS NOT NULL"
            " GROUP BY note, type, category_id ORDER BY uses",
            (user_id,),
        )
        return await cur.fetchall()


async def count_existing(user_id: int, first: str, last: str) -> dict[tuple, int]:
    """How many entries exist per (date, type, amount), to spot a statement imported twice."""
    async with get_db() as db:
        cur = await db.execute(
            "SELECT txn_date, type, amount, COUNT(*) as n FROM transactions"
            " WHERE user_id = ? AND txn_date >= ? AND txn_date <= ?"
            " GROUP BY txn_date, type, amount",
            (user_id, first, last),
        )
        return {
            (r["txn_date"], r["type"], round(float(r["amount"]), 2)): r["n"]
            for r in await cur.fetchall()
        }


async def import_transactions(user_id: int, rows: list[dict]) -> int:
    """All or nothing: a bad row saves none of them."""
    async with get_db() as db:
        for category_id in {r["category_id"] for r in rows}:
            await _check_category(db, user_id, category_id)
        for r in rows:
            await _insert_transaction(
                db, user_id, r["type"], r["amount"], r["category_id"], r["note"] or None, r["txn_date"]
            )
        await db.commit()
    return len(rows)


# ── Income plan ───────────────────────────────────────────────────────────────────────

async def get_planned_income(user_id: int, month: str) -> float | None:
    """What the person expects to earn. Carries forward until they change it."""
    async with get_db() as db:
        cur = await db.execute(
            "SELECT amount FROM income_plans WHERE user_id = ? AND month <= ?"
            " ORDER BY month DESC LIMIT 1",
            (user_id, month),
        )
        row = await cur.fetchone()
        return float(row["amount"]) if row and row["amount"] > 0 else None


async def set_planned_income(user_id: int, month: str, amount: float) -> None:
    """Zero means no plan: use what actually came in."""
    async with get_db() as db:
        await db.execute(
            "DELETE FROM income_plans WHERE user_id = ? AND month = ?", (user_id, month)
        )
        await db.execute(
            "INSERT INTO income_plans (user_id, month, amount) VALUES (?, ?, ?)",
            (user_id, month, amount),
        )
        await db.commit()


# ── Calendar, charts and summaries ────────────────────────────────────────────────────

async def _sums(user_id: int, scope: str, month: str) -> dict:
    where, owner_id, start_day = await _scope(user_id, scope)
    async with get_db() as db:
        cur = await db.execute(
            "SELECT t.type, SUM(t.amount) as total FROM transactions t WHERE " + where
            + " AND t.txn_date >= ? AND t.txn_date < ? GROUP BY t.type",
            (owner_id, *month_bounds(month, start_day)),
        )
        rows = await cur.fetchall()
    out = {"income": 0.0, "expense": 0.0}
    for row in rows:
        out[row["type"]] = round(float(row["total"]), 2)
    return out


async def get_monthly_summary(user_id: int, month: str) -> dict:
    out = await _sums(user_id, "mine", month)
    out["net"] = round(out["income"] - out["expense"], 2)
    return out


async def get_calendar(user_id: int, scope: str, month: str | None, today: _date) -> dict:
    """Everything the month sheet shows, worked out once so no two screens disagree."""
    where, owner_id, start_day = await _scope(user_id, scope)
    this_month = month_of(today, start_day)
    month = month or this_month
    days = month_days(month, start_day)
    start, end = month_bounds(month, start_day)

    async with get_db() as db:
        cur = await db.execute(
            "SELECT t.txn_date, t.type, t.user_id, SUM(t.amount) as total"
            " FROM transactions t WHERE " + where
            + " AND t.txn_date >= ? AND t.txn_date < ?"
            " GROUP BY t.txn_date, t.type, t.user_id",
            (owner_id, start, end),
        )
        rows = await cur.fetchall()

    by_day: dict[str, dict] = {}
    totals = {"income": 0.0, "expense": 0.0}
    paid_by: dict[int, float] = defaultdict(float)
    for r in rows:
        total = float(r["total"])
        totals[r["type"]] += total
        cell = by_day.setdefault(
            r["txn_date"], {"date": r["txn_date"], "spent": 0.0, "income": 0.0, "by": {}}
        )
        if r["type"] == "expense":
            cell["spent"] = round(cell["spent"] + total, 2)
            cell["by"][str(r["user_id"])] = round(total, 2)
            paid_by[r["user_id"]] += total
        else:
            cell["income"] = round(cell["income"] + total, 2)

    planned, limit, bills, people, household = None, None, [], [], None
    if scope == "home":
        household = dict(await get_user_household(user_id))
        people = [
            {"id": m["id"], "name": m["name"], "spent": round(paid_by[m["id"]], 2)}
            for m in await get_household_members(household["id"])
        ]
        budgets = await get_budgets(user_id, month, scope)
        limit = sum(b["limit_amount"] for b in budgets if b["period_months"] == 1) or None
    else:
        planned = await get_planned_income(user_id, month)
        limit = planned if planned is not None else (totals["income"] or None)
        bills = await get_bill_dues(user_id, month, today)

    spent = round(totals["expense"], 2)
    bills_due = round(sum(b["amount"] for b in bills if not b["paid"]), 2)
    left = None if limit is None else round(limit - spent, 2)
    days_left = (days[-1] - today).days + 1 if month == this_month else 0
    per_day = None
    if left is not None and days_left > 0:
        per_day = round((left - bills_due) / days_left, 2)

    return {
        "scope": scope, "month": month, "this_month": this_month, "start_day": start_day,
        "start": start, "end": days[-1].isoformat(), "today": today.isoformat(),
        "days": sorted(by_day.values(), key=lambda d: d["date"]),
        "income": round(totals["income"], 2), "planned_income": planned,
        "spent": spent, "limit": limit, "left": left, "bills_due": bills_due,
        "days_left": days_left, "per_day": per_day,
        "bills": bills, "people": people,
        "household_name": household["name"] if household else None,
    }


async def get_monthly_trend(user_id: int, months: int, today: _date) -> list[dict]:
    """Income and spending for the last `months` salary months, oldest first."""
    _, _, start_day = await _scope(user_id, "mine")
    this_month = month_of(today, start_day)
    names = [shift_month(this_month, -i) for i in range(months - 1, -1, -1)]
    data = {m: {"month": m, "income": 0.0, "expense": 0.0} for m in names}
    start, _ = month_bounds(names[0], start_day)
    _, end = month_bounds(names[-1], start_day)
    async with get_db() as db:
        cur = await db.execute(
            "SELECT txn_date, type, SUM(amount) as total FROM transactions"
            " WHERE user_id = ? AND txn_date >= ? AND txn_date < ? GROUP BY txn_date, type",
            (user_id, start, end),
        )
        rows = await cur.fetchall()
    for r in rows:
        data[month_of(_date.fromisoformat(r["txn_date"]), start_day)][r["type"]] += float(r["total"])
    return [data[m] for m in names]


async def get_category_breakdown(user_id: int, month: str, scope: str = "mine"):
    where, owner_id, start_day = await _scope(user_id, scope)
    async with get_db() as db:
        cur = await db.execute(
            "SELECT c.name, c.color, c.icon, SUM(t.amount) as total"
            " FROM transactions t JOIN categories c ON t.category_id = c.id WHERE " + where
            + " AND t.type = 'expense' AND t.txn_date >= ? AND t.txn_date < ?"
            " GROUP BY c.id, c.name, c.color, c.icon ORDER BY total DESC",
            (owner_id, *month_bounds(month, start_day)),
        )
        return await cur.fetchall()


async def get_daily_spend(user_id: int, month: str) -> list[dict]:
    """Every day of the salary month in order, including days with nothing spent."""
    _, _, start_day = await _scope(user_id, "mine")
    async with get_db() as db:
        cur = await db.execute(
            "SELECT txn_date, SUM(amount) as total FROM transactions"
            " WHERE user_id = ? AND type = 'expense' AND txn_date >= ? AND txn_date < ?"
            " GROUP BY txn_date",
            (user_id, *month_bounds(month, start_day)),
        )
        spent = {r["txn_date"]: float(r["total"]) for r in await cur.fetchall()}
    return [
        {"date": d.isoformat(), "total": spent.get(d.isoformat(), 0.0)}
        for d in month_days(month, start_day)
    ]


async def get_category_months(user_id: int, today: _date, back: int = 3) -> list[dict]:
    """Spending per category this salary month and in each of the `back` before it."""
    this_month = await current_month(user_id, today)
    out: dict[str, dict] = {}
    for i in range(back + 1):
        for r in await get_category_breakdown(user_id, shift_month(this_month, -i)):
            row = out.setdefault(r["name"], {"category": r["name"], "icon": r["icon"], "now": 0.0, "before": []})
            if i == 0:
                row["now"] = float(r["total"])
            else:
                row["before"].append(float(r["total"]))
    return list(out.values())


async def get_recent_unmarked(user_id: int, since: str):
    async with get_db() as db:
        cur = await db.execute(
            "SELECT t.id, t.category_id, t.amount, t.note, t.txn_date, t.type, c.name as category_name"
            " FROM transactions t JOIN categories c ON t.category_id = c.id"
            " WHERE t.user_id = ? AND t.txn_date >= ?"
            " AND NOT EXISTS (SELECT 1 FROM bill_payments p WHERE p.transaction_id = t.id)"
            " ORDER BY t.txn_date",
            (user_id, since),
        )
        return await cur.fetchall()


# ── Budget queries ────────────────────────────────────────────────────────────────────

_BUDGET_SELECT = (
    "SELECT b.*, c.name as category_name, c.icon as category_icon, c.color as category_color"
    " FROM budgets b JOIN categories c ON b.category_id = c.id"
)
_BUDGET_MINE = " WHERE b.user_id = ?"
_BUDGET_HOME = " WHERE b.household_id = ?"


async def _budget_out(b, where: str, owner_id: int, start_day: int) -> dict:
    period = int(b["period_months"] or 1)
    async with get_db() as db:
        cur = await db.execute(
            "SELECT COALESCE(SUM(t.amount), 0) as spent FROM transactions t WHERE " + where
            + " AND t.category_id = ? AND t.type = 'expense' AND t.txn_date >= ? AND t.txn_date < ?",
            (owner_id, b["category_id"], *month_bounds(b["month"], start_day, period)),
        )
        row = await cur.fetchone()
    return {
        "id": b["id"], "category_id": b["category_id"], "month": b["month"],
        "limit_amount": float(b["amount"]), "period_months": period,
        "category_name": b["category_name"], "category_icon": b["category_icon"],
        "category_color": b["category_color"], "spent": round(float(row["spent"]), 2),
    }


async def get_budgets(user_id: int, month: str, scope: str = "mine") -> list[dict]:
    """Budgets running in this month, including longer ones that began earlier."""
    where, owner_id, start_day = await _scope(user_id, scope)
    async with get_db() as db:
        cur = await db.execute(
            _BUDGET_SELECT + (_BUDGET_HOME if scope == "home" else _BUDGET_MINE)
            + " AND b.month <= ? AND b.month > ? ORDER BY c.sort_order, c.id, b.month",
            (owner_id, month, shift_month(month, -12)),
        )
        rows = await cur.fetchall()
    return [
        await _budget_out(b, where, owner_id, start_day)
        for b in rows
        if shift_month(b["month"], int(b["period_months"] or 1)) > month
    ]


async def get_budget(user_id: int, budget_id: int, scope: str = "mine") -> dict | None:
    where, owner_id, start_day = await _scope(user_id, scope)
    async with get_db() as db:
        cur = await db.execute(
            _BUDGET_SELECT + (_BUDGET_HOME if scope == "home" else _BUDGET_MINE) + " AND b.id = ?",
            (owner_id, budget_id),
        )
        row = await cur.fetchone()
    return await _budget_out(row, where, owner_id, start_day) if row else None


async def create_budget(
    user_id: int, category_id: int, month: str, amount: float,
    period_months: int = 1, scope: str = "mine",
) -> int:
    _, owner_id, _ = await _scope(user_id, scope)
    home = scope == "home"
    if any(b["category_id"] == category_id for b in await get_budgets(user_id, month, scope)):
        raise Refused("That category already has a budget this month")
    async with get_db() as db:
        await _check_category(db, user_id, category_id, defaults_only=home)
        cur = await db.execute(
            "INSERT INTO budgets (user_id, household_id, category_id, month, amount, period_months)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (None if home else owner_id, owner_id if home else None,
             category_id, month, amount, period_months),
        )
        await db.commit()
        return cur.lastrowid


async def copy_budgets(user_id: int, month: str, scope: str = "mine") -> int:
    """Repeat last month's one-month budgets, skipping categories that already have one."""
    copied = 0
    taken = {b["category_id"] for b in await get_budgets(user_id, month, scope)}
    for b in await get_budgets(user_id, shift_month(month, -1), scope):
        if b["period_months"] == 1 and b["category_id"] not in taken:
            await create_budget(user_id, b["category_id"], month, b["limit_amount"], 1, scope)
            copied += 1
    return copied


async def update_budget(user_id: int, budget_id: int, amount: float, scope: str = "mine") -> bool:
    _, owner_id, _ = await _scope(user_id, scope)
    async with get_db() as db:
        cur = await db.execute(
            "UPDATE budgets SET amount = ? WHERE id = ? AND "
            + ("household_id = ?" if scope == "home" else "user_id = ?"),
            (amount, budget_id, owner_id),
        )
        await db.commit()
        return cur.rowcount > 0


async def delete_budget(user_id: int, budget_id: int, scope: str = "mine") -> bool:
    _, owner_id, _ = await _scope(user_id, scope)
    async with get_db() as db:
        cur = await db.execute(
            "DELETE FROM budgets WHERE id = ? AND "
            + ("household_id = ?" if scope == "home" else "user_id = ?"),
            (budget_id, owner_id),
        )
        await db.commit()
        return cur.rowcount > 0


# ── Bills that repeat ─────────────────────────────────────────────────────────────────

_BILL_SELECT = (
    "SELECT b.*, c.name as category_name, c.icon as category_icon, c.color as category_color"
    " FROM bills b JOIN categories c ON b.category_id = c.id WHERE b.user_id = ?"
)


def _due_dates(bill, start: str, end: str) -> list[str]:
    """Due dates in [start, end). A bill due on the 31st falls on a short month's last day."""
    first = _date.fromisoformat(bill["first_due"])
    begin = _date.fromisoformat(start)
    step = int(bill["every_months"])
    # Begin a step early: month arithmetic is clamped at short months
    k = max(0, ((begin.year - first.year) * 12 + begin.month - first.month) // step - 1)
    out = []
    while True:
        due = (first + relativedelta(months=k * step)).isoformat()
        if due >= end or (bill["last_due"] and due > bill["last_due"]):
            return out
        if due >= start:
            out.append(due)
        k += 1


async def get_bills(user_id: int):
    async with get_db() as db:
        cur = await db.execute(_BILL_SELECT + " ORDER BY b.name, b.id", (user_id,))
        return await cur.fetchall()


async def get_bill(user_id: int, bill_id: int):
    async with get_db() as db:
        cur = await db.execute(_BILL_SELECT + " AND b.id = ?", (user_id, bill_id))
        return await cur.fetchone()


async def get_bill_dues(user_id: int, month: str, today: _date) -> list[dict]:
    """Each time a bill falls due in this salary month, and whether it is paid."""
    _, _, start_day = await _scope(user_id, "mine")
    start, end = month_bounds(month, start_day)
    bills = await get_bills(user_id)
    async with get_db() as db:
        cur = await db.execute(
            "SELECT p.bill_id, p.due_date, t.amount, t.txn_date FROM bill_payments p"
            " JOIN bills b ON b.id = p.bill_id JOIN transactions t ON t.id = p.transaction_id"
            " WHERE b.user_id = ? AND p.due_date >= ? AND p.due_date < ?",
            (user_id, start, end),
        )
        paid = {(r["bill_id"], r["due_date"]): r for r in await cur.fetchall()}
    dues = []
    for bill in bills:
        for due in _due_dates(bill, start, end):
            payment = paid.get((bill["id"], due))
            dues.append({
                "bill_id": bill["id"], "name": bill["name"], "due_date": due,
                "amount": float(payment["amount"] if payment else bill["amount"]),
                "category_name": bill["category_name"], "category_icon": bill["category_icon"],
                "paid": payment is not None,
                "paid_on": payment["txn_date"] if payment else None,
                "overdue": payment is None and due < today.isoformat(),
            })
    return sorted(dues, key=lambda d: (d["due_date"], d["name"]))


async def create_bill(user_id: int, data: dict) -> int:
    async with get_db() as db:
        await _check_category(db, user_id, data["category_id"])
        await _household_for(db, user_id, data["visibility"])
        cur = await db.execute(
            "INSERT INTO bills (user_id, name, amount, category_id, every_months, first_due, last_due, visibility)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, data["name"], data["amount"], data["category_id"], data["every_months"],
             data["first_due"], data["last_due"], data["visibility"]),
        )
        await db.commit()
        return cur.lastrowid


async def update_bill(user_id: int, bill_id: int, data: dict) -> bool:
    async with get_db() as db:
        await _check_category(db, user_id, data["category_id"])
        await _household_for(db, user_id, data["visibility"])
        cur = await db.execute(
            "UPDATE bills SET name=?, amount=?, category_id=?, every_months=?, first_due=?,"
            " last_due=?, visibility=? WHERE id=? AND user_id=?",
            (data["name"], data["amount"], data["category_id"], data["every_months"],
             data["first_due"], data["last_due"], data["visibility"], bill_id, user_id),
        )
        await db.commit()
        return cur.rowcount > 0


async def delete_bill(user_id: int, bill_id: int) -> bool:
    """Stops the bill. Expenses already recorded for it stay."""
    async with get_db() as db:
        cur = await db.execute("DELETE FROM bills WHERE id = ? AND user_id = ?", (bill_id, user_id))
        await db.commit()
        return cur.rowcount > 0


async def pay_bill(user_id: int, bill_id: int, due_date: str, amount: float, paid_on: str) -> dict | None:
    """Mark one due date paid. Uses a matching expense if it is already there, so
    a payment that also came in from a bank statement is not counted twice."""
    bill = await get_bill(user_id, bill_id)
    if not bill:
        return None
    next_day = (_date.fromisoformat(due_date) + timedelta(days=1)).isoformat()
    if due_date not in _due_dates(bill, due_date, next_day):
        raise Refused("This bill is not due on that date")
    near = _date.fromisoformat(paid_on)
    async with get_db() as db:
        cur = await db.execute(
            "SELECT id FROM bill_payments WHERE bill_id = ? AND due_date = ?", (bill_id, due_date)
        )
        if await cur.fetchone():
            raise Refused("This bill is already marked paid")
        cur = await db.execute(
            "SELECT t.id FROM transactions t WHERE t.user_id = ? AND t.type = 'expense'"
            " AND t.category_id = ? AND ABS(t.amount - ?) < 0.01"
            " AND t.txn_date >= ? AND t.txn_date <= ?"
            " AND NOT EXISTS (SELECT 1 FROM bill_payments p WHERE p.transaction_id = t.id)"
            " ORDER BY t.txn_date DESC LIMIT 1",
            (user_id, bill["category_id"], amount,
             (near - timedelta(days=3)).isoformat(), (near + timedelta(days=3)).isoformat()),
        )
        existing = await cur.fetchone()
        if existing:
            txn_id = existing["id"]
        else:
            txn_id = await _insert_transaction(
                db, user_id, "expense", amount, bill["category_id"], bill["name"],
                paid_on, bill["visibility"],
            )
        await db.execute(
            "INSERT INTO bill_payments (bill_id, due_date, transaction_id, made_entry) VALUES (?, ?, ?, ?)",
            (bill_id, due_date, txn_id, 0 if existing else 1),
        )
        await db.commit()
    return {"transaction_id": txn_id, "matched_existing": existing is not None}


async def unpay_bill(user_id: int, bill_id: int, due_date: str) -> bool:
    """Undo. Removes the expense only if marking the bill paid created it."""
    async with get_db() as db:
        cur = await db.execute(
            "SELECT p.id, p.transaction_id, p.made_entry FROM bill_payments p"
            " JOIN bills b ON b.id = p.bill_id"
            " WHERE p.bill_id = ? AND p.due_date = ? AND b.user_id = ?",
            (bill_id, due_date, user_id),
        )
        row = await cur.fetchone()
        if not row:
            return False
        await db.execute("DELETE FROM bill_payments WHERE id = ?", (row["id"],))
        if row["made_entry"]:
            await db.execute(
                "DELETE FROM transactions WHERE id = ? AND user_id = ?", (row["transaction_id"], user_id)
            )
        await db.commit()
        return True


# ── Export ────────────────────────────────────────────────────────────────────────────

async def export_transactions(user_id: int, year: int | None = None, month: str | None = None) -> list[dict]:
    _, _, start_day = await _scope(user_id, "mine")
    sql = (
        "SELECT t.id, t.type, t.amount, t.txn_date, t.note, t.visibility,"
        " c.name as category, c.icon as category_icon"
        " FROM transactions t JOIN categories c ON t.category_id = c.id WHERE t.user_id = ?"
    )
    params: list = [user_id]
    if year:
        sql += " AND t.txn_date >= ? AND t.txn_date < ?"
        params.extend([f"{year:04d}-01-01", f"{year + 1:04d}-01-01"])
    if month:
        sql += " AND t.txn_date >= ? AND t.txn_date < ?"
        params.extend(month_bounds(month, start_day))
    sql += " ORDER BY t.txn_date DESC, t.id DESC"
    async with get_db() as db:
        cur = await db.execute(sql, params)
        return [dict(r) for r in await cur.fetchall()]


async def export_everything(user_id: int) -> dict:
    """Every record held about this person, for the download-my-data button."""
    queries = {
        "budgets": "SELECT b.id, b.month, b.amount, b.period_months, c.name as category"
                   " FROM budgets b JOIN categories c ON b.category_id = c.id"
                   " WHERE b.user_id = ? ORDER BY b.month DESC, b.id",
        "goals": "SELECT * FROM savings_goals WHERE user_id = ? ORDER BY id",
        "bills": "SELECT * FROM bills WHERE user_id = ? ORDER BY id",
        "income_plans": "SELECT month, amount FROM income_plans WHERE user_id = ? ORDER BY month",
        "categories": "SELECT id, name, icon, color, type FROM categories WHERE user_id = ? ORDER BY id",
        "household": "SELECT h.name, hm.role, hm.joined_at FROM households h"
                     " JOIN household_members hm ON hm.household_id = h.id WHERE hm.user_id = ?",
        "account": "SELECT name, email, currency, created_at, month_start_day, upi_id,"
                   " consent_version, consent_at FROM users WHERE id = ?",
    }
    out: dict = {"transactions": await export_transactions(user_id), "splits": await get_splits(user_id)}
    async with get_db() as db:
        for name, sql in queries.items():
            cur = await db.execute(sql, (user_id,))
            out[name] = [dict(r) for r in await cur.fetchall()]
    out["account"] = out["account"][0]
    return out


# ── Referrals ─────────────────────────────────────────────────────────────────────────

async def get_referral_code(user_id: int) -> str:
    async with get_db() as db:
        cur = await db.execute("SELECT code FROM referral_codes WHERE user_id = ?", (user_id,))
        row = await cur.fetchone()
        if row:
            return row["code"]
        code = _gen_code()
        await db.execute("INSERT INTO referral_codes (user_id, code) VALUES (?, ?)", (user_id, code))
        await db.commit()
        return code


async def count_referred(user_id: int) -> int:
    async with get_db() as db:
        cur = await db.execute(
            "SELECT COUNT(*) as n FROM users u JOIN referral_codes r ON r.code = u.referred_by"
            " WHERE r.user_id = ?",
            (user_id,),
        )
        return (await cur.fetchone())["n"]

# ── Savings goal queries ──────────────────────────────────────────────────────────────

async def get_goals(user_id: int):
    async with get_db() as db:
        cur = await db.execute(
            "SELECT * FROM savings_goals WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        )
        return await cur.fetchall()


async def get_goal(user_id: int, goal_id: int):
    async with get_db() as db:
        cur = await db.execute(
            "SELECT * FROM savings_goals WHERE id = ? AND user_id = ?",
            (goal_id, user_id),
        )
        return await cur.fetchone()


async def create_goal(
    user_id: int, name: str, target_amount: float, saved_amount: float,
    target_date: str | None, icon: str, color: str,
    scheme_type: str | None = None, institution: str | None = None,
    scheme_notes: str | None = None,
) -> int:
    async with get_db() as db:
        cur = await db.execute(
            "INSERT INTO savings_goals"
            " (user_id, name, target_amount, saved_amount, target_date, icon, color,"
            "  scheme_type, institution, scheme_notes)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, name, target_amount, saved_amount, target_date, icon, color,
             scheme_type, institution, scheme_notes),
        )
        await db.commit()
        return cur.lastrowid


async def update_goal(user_id: int, goal_id: int, data: dict) -> bool:
    goal = await get_goal(user_id, goal_id)
    if not goal:
        return False
    g = {**dict(goal), **data}
    if g["status"] == "completed" and g["saved_amount"] < g["target_amount"]:
        g["status"] = "active"
    async with get_db() as db:
        await db.execute(
            "UPDATE savings_goals SET name=?, target_amount=?, target_date=?,"
            " icon=?, color=?, status=?, scheme_type=?, institution=?, scheme_notes=?,"
            " updated_at=CURRENT_TIMESTAMP"
            " WHERE id=? AND user_id=?",
            (
                g["name"], g["target_amount"], g["target_date"], g["icon"], g["color"], g["status"],
                g["scheme_type"], g["institution"], g["scheme_notes"], goal_id, user_id,
            ),
        )
        await db.commit()
    return True


async def delete_goal(user_id: int, goal_id: int) -> bool:
    async with get_db() as db:
        cur = await db.execute(
            "DELETE FROM savings_goals WHERE id = ? AND user_id = ?", (goal_id, user_id)
        )
        await db.commit()
        return cur.rowcount > 0


async def deposit_to_goal(user_id: int, goal_id: int, amount: float, on: str) -> bool:
    """Add to a goal and record the same amount as a Savings expense."""
    goal = await get_goal(user_id, goal_id)
    if not goal:
        return False
    remaining = round(goal["target_amount"] - goal["saved_amount"], 2)
    if remaining <= 0:
        raise Refused("This goal is already complete")
    amount = min(amount, remaining)
    async with get_db() as db:
        await db.execute(
            "UPDATE savings_goals SET saved_amount=?, status=?, updated_at=CURRENT_TIMESTAMP"
            " WHERE id=? AND user_id=?",
            (round(goal["saved_amount"] + amount, 2),
             "completed" if amount == remaining else goal["status"], goal_id, user_id),
        )
        cur = await db.execute(
            "SELECT id FROM categories WHERE name = 'Savings' AND system_default = 1 LIMIT 1"
        )
        category = await cur.fetchone()
        await _insert_transaction(
            db, user_id, "expense", amount, category["id"], "Savings: " + goal["name"], on
        )
        await db.commit()
    return True


# ── Household queries ───────────────────────────────────────────────────────────────────

def _gen_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(8))


async def get_user_household(user_id: int):
    async with get_db() as db:
        cur = await db.execute(
            "SELECT h.*, hm.role FROM households h"
            " JOIN household_members hm ON h.id = hm.household_id"
            " WHERE hm.user_id = ?",
            (user_id,),
        )
        return await cur.fetchone()


async def get_household_members(household_id: int):
    async with get_db() as db:
        cur = await db.execute(
            "SELECT u.id, u.name, u.email, hm.role, hm.joined_at"
            " FROM household_members hm JOIN users u ON hm.user_id = u.id"
            " WHERE hm.household_id = ? ORDER BY hm.joined_at, hm.id",
            (household_id,),
        )
        return await cur.fetchall()


async def _owned_household(user_id: int):
    household = await get_user_household(user_id)
    if not household:
        raise Refused("You are not in a household")
    if household["role"] != "owner":
        raise Refused("Only the household owner can do that")
    return household


async def _unshare(db, household_id: int, user_id: int) -> None:
    """A person's shared entries and bills become personal again when they leave."""
    await db.execute(
        "UPDATE transactions SET visibility = 'personal', household_id = NULL"
        " WHERE household_id = ? AND user_id = ?",
        (household_id, user_id),
    )
    await db.execute(
        "UPDATE bills SET visibility = 'personal' WHERE user_id = ?", (user_id,)
    )


async def _set_owner(db, household_id: int, old_owner: int, new_owner: int) -> None:
    await db.execute(
        "UPDATE household_members SET role = 'member' WHERE household_id = ? AND user_id = ?",
        (household_id, old_owner),
    )
    await db.execute(
        "UPDATE household_members SET role = 'owner' WHERE household_id = ? AND user_id = ?",
        (household_id, new_owner),
    )
    # created_by cascades on delete, so it must follow the owner
    await db.execute("UPDATE households SET created_by = ? WHERE id = ?", (new_owner, household_id))


async def create_household(user_id: int, name: str) -> int:
    if await get_user_household(user_id):
        raise Refused("You are already in a household")
    user = await get_user_by_id(user_id)
    async with get_db() as db:
        cur = await db.execute(
            "INSERT INTO households (name, invite_code, created_by, month_start_day) VALUES (?, ?, ?, ?)",
            (name, _gen_code(), user_id, user["month_start_day"]),
        )
        household_id = cur.lastrowid
        await db.execute(
            "INSERT INTO household_members (household_id, user_id, role) VALUES (?, ?, 'owner')",
            (household_id, user_id),
        )
        await db.commit()
        return household_id


async def join_household(user_id: int, invite_code: str) -> bool:
    """False when the code is wrong."""
    if await get_user_household(user_id):
        raise Refused("You are already in a household")
    user = await get_user_by_id(user_id)
    async with get_db() as db:
        cur = await db.execute(
            "SELECT h.id, u.currency FROM households h JOIN users u ON u.id = h.created_by"
            " WHERE h.invite_code = ?",
            (invite_code,),
        )
        row = await cur.fetchone()
        if not row:
            return False
        if row["currency"] != user["currency"]:
            raise Refused(
                "This household uses " + row["currency"] + ". Change your currency in Settings to join."
            )
        await db.execute(
            "INSERT INTO household_members (household_id, user_id) VALUES (?, ?)", (row["id"], user_id)
        )
        await db.commit()
        return True


async def update_household(user_id: int, name: str, month_start_day: int) -> None:
    household = await _owned_household(user_id)
    async with get_db() as db:
        await db.execute(
            "UPDATE households SET name = ?, month_start_day = ? WHERE id = ?",
            (name, month_start_day, household["id"]),
        )
        await db.commit()


async def renew_invite_code(user_id: int) -> None:
    household = await _owned_household(user_id)
    async with get_db() as db:
        await db.execute(
            "UPDATE households SET invite_code = ? WHERE id = ?", (_gen_code(), household["id"])
        )
        await db.commit()


async def transfer_household(user_id: int, member_id: int) -> None:
    household = await _owned_household(user_id)
    members = {m["id"] for m in await get_household_members(household["id"])}
    if member_id not in members or member_id == user_id:
        raise Refused("Choose another member of this household")
    async with get_db() as db:
        await _set_owner(db, household["id"], user_id, member_id)
        await db.commit()


async def remove_member(user_id: int, member_id: int) -> None:
    household = await _owned_household(user_id)
    if member_id == user_id:
        raise Refused("To leave, use Leave household")
    async with get_db() as db:
        cur = await db.execute(
            "DELETE FROM household_members WHERE household_id = ? AND user_id = ?",
            (household["id"], member_id),
        )
        if cur.rowcount == 0:
            raise Refused("That person is not in this household")
        await _unshare(db, household["id"], member_id)
        # Otherwise the person could walk straight back in
        await db.execute(
            "UPDATE households SET invite_code = ? WHERE id = ?", (_gen_code(), household["id"])
        )
        await db.commit()


async def leave_household(user_id: int) -> None:
    """The last person out deletes the household, and its shared budgets with it."""
    household = await get_user_household(user_id)
    if not household:
        raise Refused("You are not in a household")
    alone = len(await get_household_members(household["id"])) == 1
    if household["role"] == "owner" and not alone:
        raise Refused("Make someone else the owner before you leave")
    async with get_db() as db:
        await _unshare(db, household["id"], user_id)
        if alone:
            await db.execute("DELETE FROM households WHERE id = ?", (household["id"],))
        else:
            await db.execute(
                "DELETE FROM household_members WHERE household_id = ? AND user_id = ?",
                (household["id"], user_id),
            )
        await db.commit()


# ── Profile queries ─────────────────────────────────────────────────────────────────────

async def update_user_profile(user_id: int, data: dict) -> None:
    user = {**dict(await get_user_by_id(user_id)), **data}
    if "currency" in data:
        household = await get_user_household(user_id)
        if household and len(await get_household_members(household["id"])) > 1:
            current = await get_user_by_id(user_id)
            if current["currency"] != data["currency"]:
                raise Refused("Everyone in a household uses the same currency. Leave it first to change yours.")
    async with get_db() as db:
        await db.execute(
            "UPDATE users SET name=?, currency=?, month_start_day=?, upi_id=? WHERE id=?",
            (user["name"], user["currency"], user["month_start_day"], user["upi_id"], user_id),
        )
        await db.commit()


async def update_user_password(user_id: int, new_hash: str) -> None:
    """Also signs out every other device."""
    async with get_db() as db:
        await db.execute(
            "UPDATE users SET password_hash=?, token_version = token_version + 1 WHERE id=?",
            (new_hash, user_id),
        )
        await db.commit()


async def get_user_stats(user_id: int) -> dict:
    async with get_db() as db:
        cur = await db.execute(
            "SELECT COUNT(*) as total_txns,"
            " COALESCE(SUM(CASE WHEN type='expense' THEN amount END), 0) as total_spent,"
            " COALESCE(SUM(CASE WHEN type='income' THEN amount END), 0) as total_earned"
            " FROM transactions WHERE user_id=?",
            (user_id,),
        )
        return dict(await cur.fetchone())


# ── Splits (bill splitting) ──────────────────────────────────────────────────────────────

async def get_splits(user_id: int) -> list:
    async with get_db() as db:
        cur = await db.execute(
            "SELECT * FROM splits WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        )
        rows = await cur.fetchall()
        result = []
        for row in rows:
            split = dict(row)
            mcur = await db.execute(
                "SELECT * FROM split_members WHERE split_id = ? ORDER BY id",
                (row["id"],),
            )
            members = [dict(m) for m in await mcur.fetchall()]
            split["members"] = members
            result.append(split)
        return result


async def create_split(user_id: int, title: str, total_amount: float, members: list) -> int:
    async with get_db() as db:
        cur = await db.execute(
            "INSERT INTO splits (user_id, title, total_amount) VALUES (?, ?, ?)",
            (user_id, title, total_amount),
        )
        await db.commit()
        split_id = cur.lastrowid
        for m in members:
            await db.execute(
                "INSERT INTO split_members (split_id, name, share_amount) VALUES (?, ?, ?)",
                (split_id, m["name"], m["share_amount"]),
            )
        await db.commit()
        return split_id


async def delete_split(user_id: int, split_id: int) -> bool:
    async with get_db() as db:
        cur = await db.execute(
            "DELETE FROM splits WHERE id = ? AND user_id = ?", (split_id, user_id)
        )
        await db.commit()
        return cur.rowcount > 0


async def toggle_split_member_paid(user_id: int, split_id: int, member_id: int) -> bool:
    async with get_db() as db:
        cur = await db.execute(
            "SELECT id FROM splits WHERE id = ? AND user_id = ?", (split_id, user_id)
        )
        if not await cur.fetchone():
            return False
        await db.execute(
            "UPDATE split_members SET paid = CASE WHEN paid = 1 THEN 0 ELSE 1 END"
            " WHERE id = ? AND split_id = ?",
            (member_id, split_id),
        )
        await db.commit()
        return True
