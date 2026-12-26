from fastapi import APIRouter, Depends, HTTPException, status

from auth.jwt import get_current_user
from database import db
from schemas.models import BudgetCopy, BudgetCreate, BudgetOut, BudgetUpdate, Month, Scope

router = APIRouter()


@router.get("", response_model=list[BudgetOut])
async def list_budgets(month: Month, scope: Scope = "mine", current_user: dict = Depends(get_current_user)):
    return await db.get_budgets(current_user["id"], month, scope)


@router.post("", response_model=BudgetOut, status_code=status.HTTP_201_CREATED)
async def create_budget(body: BudgetCreate, current_user: dict = Depends(get_current_user)):
    budget_id = await db.create_budget(
        current_user["id"], body.category_id, body.month, body.amount, body.period_months, body.scope
    )
    return await db.get_budget(current_user["id"], budget_id, body.scope)


@router.post("/copy")
async def copy_last_month(body: BudgetCopy, current_user: dict = Depends(get_current_user)):
    return {"copied": await db.copy_budgets(current_user["id"], body.month, body.scope)}


@router.put("/{budget_id}", response_model=BudgetOut)
async def update_budget(budget_id: int, body: BudgetUpdate, current_user: dict = Depends(get_current_user)):
    if not await db.update_budget(current_user["id"], budget_id, body.amount, body.scope):
        raise HTTPException(status_code=404, detail="Budget not found")
    return await db.get_budget(current_user["id"], budget_id, body.scope)


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_budget(budget_id: int, scope: Scope = "mine", current_user: dict = Depends(get_current_user)):
    if not await db.delete_budget(current_user["id"], budget_id, scope):
        raise HTTPException(status_code=404, detail="Budget not found")
