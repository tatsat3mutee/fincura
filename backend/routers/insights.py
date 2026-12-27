"""Insights router: unusual spending, goal estimates, month-end estimate."""
from datetime import date

from fastapi import APIRouter, Depends

from auth.jwt import get_current_user
from database import db
from routers.charts import user_today
from services.months import shift_month

router = APIRouter()


@router.get("/anomalies")
async def anomalies(today: date = Depends(user_today), current_user=Depends(get_current_user)):
    """Categories already past 1.5 times their average over the last three salary months."""
    flags = []
    for row in await db.get_category_months(current_user["id"], today):
        if not row["before"]:
            continue
        average = sum(row["before"]) / len(row["before"])
        if row["now"] > average * 1.5:
            flags.append({
                "category": row["category"], "icon": row["icon"],
                "avg_3m": round(average, 2), "current_month": round(row["now"], 2),
                "ratio": round(row["now"] / average, 2),
            })
    return sorted(flags, key=lambda f: f["ratio"], reverse=True)


@router.get("/goal-projections")
async def goal_projections(today: date = Depends(user_today), current_user=Depends(get_current_user)):
    """For each open goal, when it completes if saving carries on at the recent rate."""
    user_id = current_user["id"]
    saved = next(
        (r["before"] for r in await db.get_category_months(user_id, today) if r["category"] == "Savings"), []
    )
    rate = sum(saved) / len(saved) if saved else 0
    this_month = await db.current_month(user_id, today)

    out = []
    for g in await db.get_goals(user_id):
        if g["status"] == "completed":
            continue
        remaining = g["target_amount"] - g["saved_amount"]
        months = remaining / rate if rate > 0 else None
        out.append({
            "id": g["id"], "name": g["name"], "remaining": round(remaining, 2),
            "monthly_rate": round(rate, 2),
            "months_to_completion": round(months, 1) if months is not None else None,
            "estimated_completion": shift_month(this_month, int(months))
            if months is not None and months < 1200 else None,
        })
    return out


@router.get("/month-projection")
async def month_projection(today: date = Depends(user_today), current_user=Depends(get_current_user)):
    """Where spending ends up if the rest of the salary month goes like it has so far."""
    cal = await db.get_calendar(current_user["id"], "mine", None, today)
    days_in_month = (date.fromisoformat(cal["end"]) - date.fromisoformat(cal["start"])).days + 1
    day = days_in_month - cal["days_left"] + 1
    rate = cal["spent"] / day
    return {
        "spent_so_far": cal["spent"], "day_of_month": day, "days_in_month": days_in_month,
        "daily_rate": round(rate, 2), "projected_month_total": round(rate * days_in_month, 2),
    }
