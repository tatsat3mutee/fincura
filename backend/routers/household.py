from fastapi import APIRouter, Depends, HTTPException, status

from auth.jwt import get_current_user
from database import db
from schemas.models import HouseholdCreate, HouseholdJoin, HouseholdMemberId, HouseholdOut, HouseholdUpdate

router = APIRouter()


async def _mine(user_id: int) -> dict:
    row = await db.get_user_household(user_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not in a household")
    household = dict(row)
    household["members"] = [dict(m) for m in await db.get_household_members(household["id"])]
    return household


@router.get("/me", response_model=HouseholdOut)
async def get_my_household(current_user: dict = Depends(get_current_user)):
    return await _mine(current_user["id"])


@router.post("", response_model=HouseholdOut, status_code=status.HTTP_201_CREATED)
async def create_household(body: HouseholdCreate, current_user: dict = Depends(get_current_user)):
    await db.create_household(current_user["id"], body.name)
    return await _mine(current_user["id"])


@router.put("", response_model=HouseholdOut)
async def update_household(body: HouseholdUpdate, current_user: dict = Depends(get_current_user)):
    await db.update_household(current_user["id"], body.name, body.month_start_day)
    return await _mine(current_user["id"])


@router.post("/join", response_model=HouseholdOut)
async def join_household(body: HouseholdJoin, current_user: dict = Depends(get_current_user)):
    if not await db.join_household(current_user["id"], body.invite_code):
        raise HTTPException(status_code=404, detail="That invite code does not match a household")
    return await _mine(current_user["id"])


@router.post("/invite-code", response_model=HouseholdOut)
async def renew_invite_code(current_user: dict = Depends(get_current_user)):
    await db.renew_invite_code(current_user["id"])
    return await _mine(current_user["id"])


@router.post("/transfer", response_model=HouseholdOut)
async def transfer(body: HouseholdMemberId, current_user: dict = Depends(get_current_user)):
    await db.transfer_household(current_user["id"], body.member_id)
    return await _mine(current_user["id"])


@router.delete("/members/{member_id}", response_model=HouseholdOut)
async def remove_member(member_id: int, current_user: dict = Depends(get_current_user)):
    await db.remove_member(current_user["id"], member_id)
    return await _mine(current_user["id"])


@router.delete("/leave", status_code=status.HTTP_204_NO_CONTENT)
async def leave_household(current_user: dict = Depends(get_current_user)):
    await db.leave_household(current_user["id"])
