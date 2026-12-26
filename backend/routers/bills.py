from fastapi import APIRouter, Depends, HTTPException, Query, status

from auth.jwt import get_current_user
from database import db
from routers.charts import user_today
from schemas.models import BillIn, BillOut, BillPay, IsoDate, Month

router = APIRouter()


@router.get("", response_model=list[BillOut])
async def list_bills(current_user: dict = Depends(get_current_user)):
    return [dict(r) for r in await db.get_bills(current_user["id"])]


@router.get("/due")
async def bills_due(
    month: Month | None = Query(None), today=Depends(user_today),
    current_user: dict = Depends(get_current_user),
):
    month = month or await db.current_month(current_user["id"], today)
    return await db.get_bill_dues(current_user["id"], month, today)


@router.post("", response_model=BillOut, status_code=status.HTTP_201_CREATED)
async def create_bill(body: BillIn, current_user: dict = Depends(get_current_user)):
    bill_id = await db.create_bill(current_user["id"], body.model_dump())
    return dict(await db.get_bill(current_user["id"], bill_id))


@router.put("/{bill_id}", response_model=BillOut)
async def update_bill(bill_id: int, body: BillIn, current_user: dict = Depends(get_current_user)):
    if not await db.update_bill(current_user["id"], bill_id, body.model_dump()):
        raise HTTPException(status_code=404, detail="Bill not found")
    return dict(await db.get_bill(current_user["id"], bill_id))


@router.delete("/{bill_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bill(bill_id: int, current_user: dict = Depends(get_current_user)):
    if not await db.delete_bill(current_user["id"], bill_id):
        raise HTTPException(status_code=404, detail="Bill not found")


@router.post("/{bill_id}/pay")
async def pay_bill(bill_id: int, body: BillPay, current_user: dict = Depends(get_current_user)):
    result = await db.pay_bill(current_user["id"], bill_id, body.due_date, body.amount, body.paid_on)
    if result is None:
        raise HTTPException(status_code=404, detail="Bill not found")
    return result


@router.delete("/{bill_id}/pay", status_code=status.HTTP_204_NO_CONTENT)
async def undo_payment(bill_id: int, due_date: IsoDate, current_user: dict = Depends(get_current_user)):
    if not await db.unpay_bill(current_user["id"], bill_id, due_date):
        raise HTTPException(status_code=404, detail="That payment was not found")
