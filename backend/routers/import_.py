"""
Bank statement import.

  POST /import/preview  reads a CSV, XLSX, XLS or PDF and suggests a category for each row. Saves nothing.
  POST /import/confirm  saves the rows the person kept, each with its own category.
"""
import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from auth.jwt import get_current_user
from database import db
from schemas.models import ImportConfirm, ImportPreviewRow
from services.bank_parser import parse_bank_statement
from services.categorizer import suggest

router = APIRouter(prefix="/import", tags=["import"])

_MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


@router.post("/preview", response_model=list[ImportPreviewRow])
async def import_preview(
    file: Annotated[UploadFile, File(description="CSV, XLSX, XLS, or PDF bank statement")],
    password: Annotated[str | None, Form(description="Password for encrypted files")] = None,
    current_user: dict = Depends(get_current_user),
):
    """422 with "password_required" or "wrong_password" for encrypted files."""
    raw = await file.read(_MAX_FILE_SIZE + 1)
    if len(raw) > _MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large (max 5 MB)")
    try:
        # Parsing a long PDF takes seconds; keep it off the event loop
        rows = await asyncio.to_thread(parse_bank_statement, raw, file.filename or "", password)
    except (PermissionError, ValueError) as e:
        raise HTTPException(status_code=422, detail=str(e))
    rows = [r for r in rows if r["amount"] and r["amount"] > 0][:1000]
    if not rows:
        return []

    user_id = current_user["id"]
    dates = [r["txn_date"] for r in rows]
    return suggest(
        rows,
        [dict(c) for c in await db.get_categories(user_id)],
        [dict(h) for h in await db.get_note_categories(user_id)],
        await db.count_existing(user_id, min(dates), max(dates)),
    )


@router.post("/confirm")
async def import_confirm(body: ImportConfirm, current_user: dict = Depends(get_current_user)):
    return {"imported": await db.import_transactions(current_user["id"], [r.model_dump() for r in body.rows])}
