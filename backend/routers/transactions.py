from fastapi import APIRouter, Depends, HTTPException, Query

from auth.jwt import get_current_user
from database import db
from schemas.models import IsoDate, Month, Scope, TransactionCreate, TransactionOut, TransactionUpdate

router = APIRouter()

_CLEARABLE = {"note", "tax_tag"}


@router.get("", response_model=list[TransactionOut])
async def list_transactions(
    scope: Scope = "mine",
    type: str | None = Query(None),
    category_id: int | None = Query(None),
    month: Month | None = Query(None),
    day: IsoDate | None = Query(None),
    q: str | None = Query(None, max_length=100),
    tax_tag: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user=Depends(get_current_user),
):
    rows = await db.get_transactions(
        current_user["id"], scope=scope,
        txn_type=type, category_id=category_id, month=month, day=day, q=q,
        tax_tag=tax_tag, limit=limit, offset=offset,
    )
    return [dict(r) for r in rows]


@router.post("", response_model=TransactionOut, status_code=201)
async def create_transaction(body: TransactionCreate, current_user=Depends(get_current_user)):
    txn_id = await db.create_transaction(
        current_user["id"], body.type, body.amount, body.category_id,
        body.note, body.txn_date, body.visibility, tax_tag=body.tax_tag,
    )
    return dict(await db.get_transaction(current_user["id"], txn_id))


@router.get("/{txn_id}", response_model=TransactionOut)
async def get_transaction(txn_id: int, current_user=Depends(get_current_user)):
    row = await db.get_transaction(current_user["id"], txn_id)
    if not row:
        raise HTTPException(404, "Transaction not found")
    return dict(row)


@router.put("/{txn_id}", response_model=TransactionOut)
async def update_transaction(txn_id: int, body: TransactionUpdate, current_user=Depends(get_current_user)):
    changes = {
        k: v for k, v in body.model_dump(exclude_unset=True).items()
        if v is not None or k in _CLEARABLE
    }
    if not await db.update_transaction(current_user["id"], txn_id, changes):
        raise HTTPException(404, "Transaction not found")
    return dict(await db.get_transaction(current_user["id"], txn_id))


@router.delete("/{txn_id}", status_code=204)
async def delete_transaction(txn_id: int, current_user=Depends(get_current_user)):
    if not await db.delete_transaction(current_user["id"], txn_id):
        raise HTTPException(404, "Transaction not found")
