import re
from datetime import date
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

# Raise this when the privacy notice changes in a way people must agree to again.
CONSENT_VERSION = "2026-12"


def _iso_date(v: str) -> str:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        raise ValueError("Use a date like 2026-12-31")
    year = date.fromisoformat(v).year  # also refuses 31 February
    if not 1950 <= year <= 2100:
        raise ValueError("That year is out of range")
    return v


def _month(v: str) -> str:
    if not re.fullmatch(r"(19[5-9]\d|20\d{2})-(0[1-9]|1[0-2])", v):
        raise ValueError("Use a month like 2026-12")
    return v


IsoDate = Annotated[str, AfterValidator(_iso_date)]
Month = Annotated[str, AfterValidator(_month)]
StartDay = Annotated[int, Field(ge=1, le=31)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Scope = Literal["mine", "home"]
Money = Annotated[float, Field(gt=0, le=10_000_000, allow_inf_nan=False)]


# ── Auth ────────────────────────────────────────────────────────────────────────────────

class UserRegister(BaseModel):
    name: Name
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    consent: bool
    ref: str | None = Field(default=None, max_length=8)

    @field_validator("consent")
    @classmethod
    def must_agree(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Agree to the privacy notice and terms to create an account")
        return v


class ForgotPassword(BaseModel):
    email: EmailStr


class ResetPassword(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=8, max_length=72)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class ResendVerificationBody(BaseModel):
    email: EmailStr


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    currency: str
    created_at: str
    email_verified: bool = False
    month_start_day: int = 1
    upi_id: str | None = None
    has_password: bool = True
    needs_consent: bool = False

    @classmethod
    def from_row(cls, row) -> "UserOut":
        return cls(
            id=row["id"], name=row["name"], email=row["email"], currency=row["currency"],
            created_at=row["created_at"], email_verified=bool(row["email_verified"]),
            month_start_day=row["month_start_day"], upi_id=row["upi_id"],
            has_password=bool(row["password_hash"]),
            needs_consent=row["consent_version"] != CONSENT_VERSION,
        )


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ── Categories ────────────────────────────────────────────────────────────────────

class CategoryOut(BaseModel):
    id: int
    name: str
    icon: str
    color: str
    type: str

    model_config = ConfigDict(from_attributes=True)


class CategoryCreate(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
    icon: str = Field(default="◎", min_length=1, max_length=8)
    color: str = Field(default="#6b6b6b", pattern=r"^#[0-9a-fA-F]{6}$")
    type: Literal["expense", "income", "both"] = "expense"


# ── Transactions ──────────────────────────────────────────────────────────────────

class TransactionCreate(BaseModel):
    type: Literal["expense", "income"]
    amount: Money
    category_id: int
    note: str | None = Field(default=None, max_length=500)
    txn_date: IsoDate
    visibility: Literal["personal", "shared"] = "personal"
    tax_tag: str | None = Field(default=None, max_length=20)


class TransactionUpdate(BaseModel):
    type: Literal["expense", "income"] | None = None
    amount: Money | None = None
    category_id: int | None = None
    note: str | None = Field(default=None, max_length=500)
    txn_date: IsoDate | None = None
    visibility: Literal["personal", "shared"] | None = None
    tax_tag: str | None = Field(default=None, max_length=20)


class TransactionOut(BaseModel):
    id: int
    user_id: int
    category_id: int
    type: str
    amount: float
    note: str | None
    txn_date: str
    visibility: str
    created_at: str
    updated_at: str
    category_name: str
    category_icon: str
    category_color: str
    added_by: str
    tax_tag: str | None = None

    model_config = ConfigDict(from_attributes=True)


# ── Budgets ────────────────────────────────────────────────────────────────────────

class BudgetCreate(BaseModel):
    category_id: int
    month: Month
    amount: Money
    period_months: int = Field(default=1)
    scope: Scope = "mine"

    @field_validator("period_months")
    @classmethod
    def period_valid(cls, v: int) -> int:
        if v not in (1, 2, 3, 6, 12):
            raise ValueError("period_months must be 1, 2, 3, 6, or 12")
        return v


class BudgetUpdate(BaseModel):
    amount: Money
    scope: Scope = "mine"


class BudgetCopy(BaseModel):
    month: Month
    scope: Scope = "mine"


class BudgetOut(BaseModel):
    id: int
    category_id: int
    month: str
    limit_amount: float
    period_months: int
    spent: float
    category_name: str
    category_icon: str
    category_color: str

    model_config = ConfigDict(from_attributes=True)


# ── Goals ─────────────────────────────────────────────────────────────────────────────

class GoalCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    target_amount: float = Field(gt=0, le=100_000_000)
    saved_amount: float = Field(default=0.0, ge=0)
    target_date: IsoDate | None = None
    icon: str = Field(default="◎", max_length=10)
    color: str = Field(default="#1a472a", pattern=r"^#[0-9a-fA-F]{6}$")
    scheme_type: str | None = Field(default=None, max_length=100)
    institution: str | None = Field(default=None, max_length=200)
    scheme_notes: str | None = Field(default=None, max_length=1000)


class GoalUpdate(BaseModel):
    name: Name | None = None
    target_amount: float | None = Field(default=None, gt=0, le=100_000_000)
    target_date: IsoDate | None = None
    icon: str | None = Field(default=None, max_length=10)
    color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    status: Literal["active", "completed", "paused"] | None = None
    scheme_type: str | None = None
    institution: str | None = None
    scheme_notes: str | None = None


class GoalDeposit(BaseModel):
    amount: float = Field(gt=0, le=100_000_000)
    on: IsoDate | None = None


class GoalOut(BaseModel):
    id: int
    name: str
    target_amount: float
    saved_amount: float
    target_date: str | None
    icon: str
    color: str
    status: str
    scheme_type: str | None = None
    institution: str | None = None
    scheme_notes: str | None = None
    created_at: str
    updated_at: str

    model_config = ConfigDict(from_attributes=True)


# ── Household ───────────────────────────────────────────────────────────────────────

class HouseholdCreate(BaseModel):
    name: Name


class HouseholdUpdate(BaseModel):
    name: Name
    month_start_day: StartDay


class HouseholdJoin(BaseModel):
    invite_code: Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, max_length=20)]


class HouseholdMemberId(BaseModel):
    member_id: int


class HouseholdMemberOut(BaseModel):
    id: int
    name: str
    email: str
    role: str
    joined_at: str

    model_config = ConfigDict(from_attributes=True)


class HouseholdOut(BaseModel):
    id: int
    name: str
    invite_code: str
    created_by: int
    created_at: str
    role: str
    month_start_day: int = 1
    members: list[HouseholdMemberOut] = []

    model_config = ConfigDict(from_attributes=True)


# ── Profile ──────────────────────────────────────────────────────────────────────────────

class ProfileUpdate(BaseModel):
    """Every field is optional so each settings card can save on its own."""
    name: Name | None = None
    currency: Literal["INR", "USD", "EUR", "GBP", "JPY"] | None = None
    month_start_day: StartDay | None = None
    upi_id: str | None = Field(default=None, max_length=100)

    @field_validator("upi_id")
    @classmethod
    def looks_like_upi(cls, v: str | None) -> str | None:
        v = (v or "").strip()
        if not v:
            return None
        if not re.fullmatch(r"[A-Za-z0-9._\-]{2,64}@[A-Za-z][A-Za-z0-9]{1,30}", v):
            raise ValueError("A UPI ID looks like name@bank")
        return v


class PlannedIncome(BaseModel):
    month: Month
    amount: float = Field(ge=0, le=100_000_000, allow_inf_nan=False)


class ChangePassword(BaseModel):
    old_password: str
    new_password: str = Field(max_length=72)

    @field_validator("new_password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class UserStatsOut(BaseModel):
    total_txns: int
    total_spent: float
    total_earned: float


# ── Splits ───────────────────────────────────────────────────────────────────────────────

class SplitMemberCreate(BaseModel):
    name: Name
    share_amount: Money


class SplitCreate(BaseModel):
    title: Name
    total_amount: Money
    members: list[SplitMemberCreate] = Field(min_length=1, max_length=50)

    @field_validator("members")
    @classmethod
    def fits_total(cls, v, info):
        total = info.data.get("total_amount")
        if total is not None and sum(m.share_amount for m in v) > total + 0.01:
            raise ValueError("The shares add up to more than the bill")
        return v


class SplitMemberOut(BaseModel):
    id: int
    name: str
    share_amount: float
    paid: bool
    model_config = ConfigDict(from_attributes=True)


class SplitOut(BaseModel):
    id: int
    title: str
    total_amount: float
    created_at: str
    members: list[SplitMemberOut]
    model_config = ConfigDict(from_attributes=True)


# ── Bills ────────────────────────────────────────────────────────────────────────────────

class BillIn(BaseModel):
    name: Name
    amount: Money
    category_id: int
    every_months: Literal[1, 2, 3, 6, 12] = 1
    first_due: IsoDate
    last_due: IsoDate | None = None
    visibility: Literal["personal", "shared"] = "personal"

    @field_validator("last_due")
    @classmethod
    def after_first(cls, v, info):
        first = info.data.get("first_due")
        if v and first and v < first:
            raise ValueError("The last date is before the first")
        return v


class BillOut(BillIn):
    id: int
    category_name: str
    category_icon: str
    category_color: str


class BillPay(BaseModel):
    due_date: IsoDate
    paid_on: IsoDate
    amount: Money


# ── Import ───────────────────────────────────────────────────────────────────────────────

class ImportPreviewRow(BaseModel):
    txn_date: str
    type: Literal["expense", "income"]
    amount: float
    note: str
    category_id: int
    category_from: Literal["you", "name", "none"]
    repeat: bool


class ImportRow(BaseModel):
    txn_date: IsoDate
    type: Literal["expense", "income"]
    amount: float = Field(gt=0, le=100_000_000, allow_inf_nan=False)
    note: str = Field(default="", max_length=500)
    category_id: int


class ImportConfirm(BaseModel):
    rows: list[ImportRow] = Field(min_length=1, max_length=1000)
