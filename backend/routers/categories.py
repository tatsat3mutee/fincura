from typing import Literal

from fastapi import APIRouter, Depends, Query

from auth.jwt import get_current_user
from database import db
from schemas.models import CategoryCreate, CategoryOut
from services.categorizer import suggest_one

router = APIRouter()


@router.get("", response_model=list[CategoryOut])
async def list_categories(current_user=Depends(get_current_user)):
    rows = await db.get_categories(current_user["id"])
    return [dict(r) for r in rows]


@router.get("/suggest")
async def suggest_category(
    note: str = Query(min_length=1, max_length=200),
    type: Literal["expense", "income"] = "expense",
    current_user=Depends(get_current_user),
):
    """The likely category for a typed line, from this person's past choices and a word list."""
    user_id = current_user["id"]
    return suggest_one(
        note, type,
        [dict(c) for c in await db.get_categories(user_id)],
        [dict(h) for h in await db.get_note_categories(user_id)],
    )


@router.post("", response_model=CategoryOut, status_code=201)
async def create_category(body: CategoryCreate, current_user=Depends(get_current_user)):
    return dict(await db.create_category(current_user["id"], body.name, body.icon, body.color, body.type))
