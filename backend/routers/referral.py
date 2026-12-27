from fastapi import APIRouter, Depends

from auth.jwt import get_current_user
from database import db

router = APIRouter(prefix="/api/referral", tags=["referral"])


@router.get("/code")
async def get_referral_code(current_user=Depends(get_current_user)):
    return {"code": await db.get_referral_code(current_user["id"])}


@router.get("/stats")
async def get_referral_stats(current_user=Depends(get_current_user)):
    return {"total_referred": await db.count_referred(current_user["id"])}
