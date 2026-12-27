import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse

from jose import JWTError, jwt
from slowapi import Limiter
from slowapi.util import get_remote_address

from auth.passwords import hash_password, verify_password
from auth.jwt import (
    ALGORITHM, SECRET_KEY,
    create_access_token,
    set_refresh_cookie, clear_auth_cookies,
    get_current_user,
)
from database.db import (
    create_google_user,
    create_user,
    get_user_by_email,
    get_user_by_google_id,
    get_user_by_id,
    link_google_account,
    reset_password,
    set_consent,
    set_reset_token,
    set_verification_token,
    verify_email_token,
)
from schemas.models import (
    CONSENT_VERSION, ForgotPassword, ResendVerificationBody, ResetPassword, TokenOut, UserLogin, UserOut, UserRegister,
)
from services import mailer

router = APIRouter()
_limiter = Limiter(key_func=get_remote_address)

GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = os.environ.get(
    "GOOGLE_REDIRECT_URI", "http://localhost:8000/api/auth/google/callback"
)
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5173")

_GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
_GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
_GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"


def _expires(hours: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S")


async def _send_verification_email(user_id: int, email: str, name: str) -> bool:
    token = secrets.token_urlsafe(32)
    await set_verification_token(user_id, token, _expires(24))
    return await mailer.send(
        email, "Verify your Fincura account", name,
        "Click the link below to verify your email address. It works for 24 hours.",
        f"{FRONTEND_URL}/verify-email?token={token}", "Verify email",
        "If you didn't create a Fincura account, ignore this email.",
    )


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
@_limiter.limit("10/minute")
async def register(request: Request, response: Response, body: UserRegister):
    if await get_user_by_email(body.email):
        raise HTTPException(status_code=409, detail="Email already registered")
    user_id = await create_user(
        body.name, body.email, hash_password(body.password),
        consent_version=CONSENT_VERSION, referred_by=body.ref,
    )
    user = await get_user_by_id(user_id)
    await _send_verification_email(user_id, body.email, body.name)
    set_refresh_cookie(response, user)
    return TokenOut(access_token=create_access_token(user_id), user=UserOut.from_row(user))


@router.post("/login", response_model=TokenOut)
@_limiter.limit("20/minute")
async def login(request: Request, response: Response, body: UserLogin):
    user = await get_user_by_email(body.email)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user["password_hash"]:
        raise HTTPException(
            status_code=400, detail="This account uses Google Sign-In. Please use 'Continue with Google'."
        )
    if not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    set_refresh_cookie(response, user)
    return TokenOut(access_token=create_access_token(user["id"]), user=UserOut.from_row(user))


@router.get("/me", response_model=UserOut)
async def me(current_user=Depends(get_current_user)):
    return UserOut.from_row(current_user)


@router.post("/refresh")
async def refresh_token(request: Request, response: Response):
    """
    Browser sends the httpOnly refresh cookie automatically to this path.
    Returns a new short-lived access token in the response body.
    Also rotates the refresh cookie.
    """
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="No refresh token")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user_id = int(payload["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    user = await get_user_by_id(user_id)
    if not user or payload.get("v", 0) != user["token_version"]:
        raise HTTPException(status_code=401, detail="Please sign in again")

    # Rotate: issue new refresh cookie + new access token
    set_refresh_cookie(response, user)
    return TokenOut(access_token=create_access_token(user_id), user=UserOut.from_row(user))


@router.post("/logout")
async def logout(response: Response):
    clear_auth_cookies(response)
    return {"message": "Logged out"}


@router.post("/verify-email")
async def verify_email(token: str):
    """Consume a verification token and mark the account as verified."""
    user = await verify_email_token(token)
    if not user:
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")
    return {"message": "Email verified"}


@router.post("/resend-verification")
@_limiter.limit("3/minute")
async def resend_verification(request: Request, current_user=Depends(get_current_user)):
    """Re-send verification email to the logged-in user if not yet verified."""
    if current_user["email_verified"]:
        return {"message": "Already verified"}
    if not await _send_verification_email(current_user["id"], current_user["email"], current_user["name"]):
        raise HTTPException(status_code=503, detail="We could not send the email. Try again in a few minutes.")
    return {"message": "Verification email sent"}


@router.post("/resend-verification-public")
@_limiter.limit("3/minute")
async def resend_verification_public(request: Request, body: ResendVerificationBody):
    """Re-send verification email by email address — no login required.

    Always returns the same message regardless of whether the email exists,
    to avoid leaking account information.
    """
    _GENERIC = {"message": "If that email has an unverified account, a new link has been sent."}
    user = await get_user_by_email(body.email)
    if not user or user["email_verified"]:
        return _GENERIC
    await _send_verification_email(user["id"], user["email"], user["name"])
    return _GENERIC


@router.post("/forgot-password")
@_limiter.limit("5/minute")
async def forgot_password(request: Request, body: ForgotPassword):
    """Always answers the same, so nobody can use it to find out who has an account."""
    user = await get_user_by_email(body.email)
    if user:
        token = secrets.token_urlsafe(32)
        await set_reset_token(user["id"], hashlib.sha256(token.encode()).hexdigest(), _expires(1))
        await mailer.send(
            user["email"], "Reset your Fincura password", user["name"],
            "Someone asked to reset the password for this account. The link works once, for 1 hour.",
            f"{FRONTEND_URL}/reset-password?token={token}", "Choose a new password",
            "If it wasn't you, ignore this email. Your password has not changed.",
        )
    return {"message": "If that email has an account, a reset link is on its way."}


@router.post("/reset-password")
@_limiter.limit("10/minute")
async def do_reset_password(request: Request, body: ResetPassword):
    token_hash = hashlib.sha256(body.token.encode()).hexdigest()
    if not await reset_password(token_hash, hash_password(body.password)):
        raise HTTPException(status_code=400, detail="This link has expired or was already used. Ask for a new one.")
    return {"message": "Password changed. Sign in with your new password."}


@router.post("/consent", response_model=UserOut)
async def give_consent(current_user=Depends(get_current_user)):
    """For Google accounts, and for everyone when the notice changes."""
    await set_consent(current_user["id"], CONSENT_VERSION)
    return UserOut.from_row(await get_user_by_id(current_user["id"]))


# ── Google OAuth ──────────────────────────────────────────────────────────────

@router.get("/google")
async def google_login():
    if not GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=501, detail="Google OAuth not configured — set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET env vars")
    state = jwt.encode(
        {"nonce": secrets.token_urlsafe(16), "exp": datetime.now(timezone.utc) + timedelta(minutes=10)},
        SECRET_KEY, algorithm=ALGORITHM,
    )
    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "access_type": "online",
    }
    return RedirectResponse(_GOOGLE_AUTH_URL + "?" + urlencode(params))


@router.get("/google/callback")
async def google_callback(code: str = "", state: str = "", error: str | None = None):
    if error or not code:
        return RedirectResponse(f"{FRONTEND_URL}/login?error=google_cancelled")
    if not GOOGLE_CLIENT_ID:
        return RedirectResponse(f"{FRONTEND_URL}/login?error=not_configured")

    try:
        jwt.decode(state, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return RedirectResponse(f"{FRONTEND_URL}/login?error=invalid_state")

    try:
        async with httpx.AsyncClient() as client:
            token_res = await client.post(_GOOGLE_TOKEN_URL, data={
                "code": code,
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "redirect_uri": GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code",
            })
            token_data = token_res.json()
            if "error" in token_data:
                return RedirectResponse(f"{FRONTEND_URL}/login?error=oauth_failed")

            info_res = await client.get(
                _GOOGLE_USERINFO_URL,
                headers={"Authorization": f"Bearer {token_data['access_token']}"},
            )
            userinfo = info_res.json()
    except Exception:
        return RedirectResponse(f"{FRONTEND_URL}/login?error=network_error")

    if not userinfo.get("verified_email"):
        return RedirectResponse(f"{FRONTEND_URL}/login?error=oauth_failed")
    google_id: str = userinfo["id"]
    email: str = userinfo["email"]
    name: str = userinfo.get("name", email.split("@")[0])

    user = await get_user_by_google_id(google_id)
    if not user:
        user = await get_user_by_email(email)
        if user:
            await link_google_account(user["id"], google_id)
            user = await get_user_by_id(user["id"])
        else:
            uid = await create_google_user(name, email, google_id)
            user = await get_user_by_id(uid)

    # Access token in URL param (15 min — short enough to be safe in transit)
    # Refresh cookie is set so the frontend can silently renew access tokens
    access_token = create_access_token(user["id"])
    redirect = RedirectResponse(f"{FRONTEND_URL}/oauth-callback?token={access_token}")
    set_refresh_cookie(redirect, user)
    return redirect
