from collections import defaultdict
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends

from auth.jwt import get_current_user
from database import db
from routers.charts import user_today

router = APIRouter()


@router.get("/recurring/detect")
async def detect_recurring(today: date = Depends(user_today), current_user=Depends(get_current_user)):
    """Entries from the last 100 days that repeat and are not already part of a bill."""
    rows = await db.get_recent_unmarked(current_user["id"], (today - timedelta(days=100)).isoformat())
    known = {b["name"].strip().lower() for b in await db.get_bills(current_user["id"])}

    groups: dict = defaultdict(list)
    for row in rows:
        key = (
            row["category_id"],
            round(float(row["amount"]), 2),
            (row["note"] or "").strip().lower()[:60],
        )
        groups[key].append(dict(row))

    candidates = []
    for (cat_id, amount, note), txns in groups.items():
        if len(txns) < 2 or note in known:
            continue
        dates = sorted(datetime.fromisoformat(t["txn_date"]) for t in txns)
        gaps = [(dates[i + 1] - dates[i]).days for i in range(len(dates) - 1)]
        avg_gap = sum(gaps) / len(gaps)

        if 5 <= avg_gap <= 9:
            pattern = "weekly"
        elif 12 <= avg_gap <= 16:
            pattern = "biweekly"
        elif 25 <= avg_gap <= 35:
            pattern = "monthly"
        else:
            continue

        candidates.append({
            "category_id": cat_id,
            "category_name": txns[0]["category_name"],
            "type": txns[0]["type"],
            "amount": amount,
            "note": note,
            "pattern": pattern,
            "avg_gap_days": round(avg_gap, 1),
            "occurrences": len(txns),
            "last_date": max(t["txn_date"] for t in txns),
            "transaction_ids": [t["id"] for t in txns],
        })

    return sorted(candidates, key=lambda x: x["occurrences"], reverse=True)
