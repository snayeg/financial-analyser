from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime


# ── Settings ────────────────────────────────────────────────────────────────

class SettingUpdate(BaseModel):
    value: str


class SettingOut(BaseModel):
    id: int
    key: str
    value: Optional[str]
    description: Optional[str]
    updated_at: Optional[datetime]

    model_config = {"from_attributes": True}


# ── Account ──────────────────────────────────────────────────────────────────

class AccountCreate(BaseModel):
    name: str
    account_type: str   # checking | savings | home_loan | car_loan
    owner: str          # me | wife | joint
    bank_name: Optional[str] = None
    account_number_last4: Optional[str] = None


class AccountUpdate(AccountCreate):
    pass


class AccountOut(AccountCreate):
    id: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Category ─────────────────────────────────────────────────────────────────

class CategoryCreate(BaseModel):
    name: str
    parent_category: Optional[str] = None
    color: Optional[str] = "#555555"
    is_income: Optional[bool] = False


class CategoryOut(CategoryCreate):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Statement ─────────────────────────────────────────────────────────────────

class StatementOut(BaseModel):
    id: int
    original_filename: Optional[str]
    account_id: int
    statement_month: Optional[int]
    statement_year: Optional[int]
    upload_date: datetime
    parsed_at: Optional[datetime]
    status: str
    error_message: Optional[str]
    transaction_count: int
    skipped_count: int = 0
    date_from: Optional[date] = None
    date_to: Optional[date] = None

    model_config = {"from_attributes": True}


# ── Transaction ───────────────────────────────────────────────────────────────

class TransactionCategoryUpdate(BaseModel):
    category_id: Optional[int]


class TransactionMerchantUpdate(BaseModel):
    merchant: Optional[str]


class CategoryNested(BaseModel):
    id: int
    name: str
    color: str
    is_income: bool
    parent_category: Optional[str]

    model_config = {"from_attributes": True}


class AccountNested(BaseModel):
    id: int
    name: str
    account_type: str
    owner: str

    model_config = {"from_attributes": True}


class TransactionOut(BaseModel):
    id: int
    account_id: int
    statement_id: Optional[int]
    date: date
    description: str
    amount: float
    transaction_type: Optional[str]
    category_id: Optional[int]
    confidence_score: float
    is_flagged: bool
    manual_override: bool
    notes: Optional[str]
    created_at: datetime
    merchant: Optional[str] = None
    is_recurring: bool = False
    recurrence_type: Optional[str] = None
    category: Optional[CategoryNested]
    account: Optional[AccountNested]

    model_config = {"from_attributes": True}


# ── Summary ───────────────────────────────────────────────────────────────────

class MonthlySummary(BaseModel):
    year: int
    month: int
    total_income: float
    total_expenses: float
    net_savings: float
    savings_rate: float
    flagged_count: int
    transaction_count: int


class CategoryBreakdown(BaseModel):
    category_id: Optional[int]
    category_name: str
    color: str
    total: float
    count: int
    percentage: float


class SummaryOut(BaseModel):
    current: MonthlySummary
    previous: Optional[MonthlySummary]
    mom_income_pct: Optional[float]
    mom_expense_pct: Optional[float]
    mom_savings_pct: Optional[float]
    category_breakdown: list[CategoryBreakdown]
    monthly_trend: list[MonthlySummary]
