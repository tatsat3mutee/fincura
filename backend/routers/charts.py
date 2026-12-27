import calendar
from datetime import date

from fastapi import APIRouter, Depends, Query

from auth.jwt import get_current_user
from database import db
from schemas.models import IsoDate, Month, Scope

router = APIRouter()


def user_today(
    today: IsoDate | None = Query(None, description="The person's local date; the server may be a day behind"),
) -> date:
    return date.fromisoformat(today) if today else date.today()


@router.get("/calendar")
async def month_calendar(
    scope: Scope = "mine", month: Month | None = Query(None),
    today: date = Depends(user_today), current_user=Depends(get_current_user),
):
    return await db.get_calendar(current_user["id"], scope, month, today)


@router.get("/summary")
async def summary(
    month: Month | None = Query(None), today: date = Depends(user_today),
    current_user=Depends(get_current_user),
):
    month = month or await db.current_month(current_user["id"], today)
    return await db.get_monthly_summary(current_user["id"], month)


@router.get("/monthly-trend")
async def monthly_trend(
    months: int = Query(6, ge=1, le=24), today: date = Depends(user_today),
    current_user=Depends(get_current_user),
):
    rows = await db.get_monthly_trend(current_user["id"], months, today)
    return {
        "labels": [calendar.month_abbr[int(r["month"][5:])] for r in rows],
        "income": [r["income"] for r in rows],
        "expense": [r["expense"] for r in rows],
    }


@router.get("/category-breakdown")
async def category_breakdown(
    month: Month | None = Query(None), scope: Scope = "mine", today: date = Depends(user_today),
    current_user=Depends(get_current_user),
):
    month = month or await db.current_month(current_user["id"], today, scope)
    rows = await db.get_category_breakdown(current_user["id"], month, scope)
    return {
        "labels": [r["name"] for r in rows],
        "amounts": [r["total"] for r in rows],
        "colors": [r["color"] for r in rows],
        "icons": [r["icon"] for r in rows],
    }


@router.get("/daily-spend")
async def daily_spend(
    month: Month | None = Query(None), today: date = Depends(user_today),
    current_user=Depends(get_current_user),
):
    month = month or await db.current_month(current_user["id"], today)
    rows = await db.get_daily_spend(current_user["id"], month)
    return {
        "labels": [str(int(r["date"][8:])) for r in rows],
        "amounts": [r["total"] for r in rows],
    }
