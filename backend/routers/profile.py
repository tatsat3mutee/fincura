from fastapi import APIRouter, Depends, HTTPException, Response

from auth.jwt import clear_auth_cookies, get_current_user, set_refresh_cookie
from auth.passwords import hash_password, verify_password
from database import db
from schemas.models import ChangePassword, PlannedIncome, ProfileUpdate, UserOut, UserStatsOut

router = APIRouter()


@router.get("", response_model=UserOut)
async def get_profile(current_user: dict = Depends(get_current_user)):
    return UserOut.from_row(current_user)


@router.put("", response_model=UserOut)
async def update_profile(body: ProfileUpdate, current_user: dict = Depends(get_current_user)):
    changes = {
        k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None or k == "upi_id"
    }
    await db.update_user_profile(current_user["id"], changes)
    return UserOut.from_row(await db.get_user_by_id(current_user["id"]))


@router.put("/planned-income", status_code=204)
async def set_planned_income(body: PlannedIncome, current_user: dict = Depends(get_current_user)):
    await db.set_planned_income(current_user["id"], body.month, body.amount)


@router.put("/password", status_code=204)
async def change_password(
    body: ChangePassword, response: Response, current_user: dict = Depends(get_current_user)
):
    if not current_user["password_hash"]:
        raise HTTPException(status_code=400, detail="This account signs in with Google and has no password")
    if not verify_password(body.old_password, current_user["password_hash"]):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    await db.update_user_password(current_user["id"], hash_password(body.new_password))
    # Other devices are signed out; keep this one signed in
    set_refresh_cookie(response, await db.get_user_by_id(current_user["id"]))


@router.get("/stats", response_model=UserStatsOut)
async def get_stats(current_user: dict = Depends(get_current_user)):
    return await db.get_user_stats(current_user["id"])


@router.delete("", status_code=204)
async def delete_account(response: Response, current_user: dict = Depends(get_current_user)):
    await db.delete_user(current_user["id"])
    clear_auth_cookies(response)
