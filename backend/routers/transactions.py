from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import extract, func

from database import get_db
from models import Transaction, Category, Account
from schemas import TransactionOut, TransactionCategoryUpdate, TransactionMerchantUpdate

router = APIRouter(prefix="/api/transactions", tags=["transactions"])


def _base_query(db: Session):
    return db.query(Transaction).options(
        joinedload(Transaction.category),
        joinedload(Transaction.account),
    )


@router.get("/", response_model=list[TransactionOut])
def list_transactions(
    month: Optional[int] = Query(None),
    year: Optional[int] = Query(None),
    account_id: Optional[int] = Query(None),
    owner: Optional[str] = Query(None),      # me | wife | joint
    account_type: Optional[str] = Query(None),
    category_id: Optional[int] = Query(None),
    flagged_only: bool = Query(False),
    skip: int = Query(0, ge=0),
    limit: int = Query(500, ge=1, le=2000),
    db: Session = Depends(get_db),
):
    q = _base_query(db)
    if month:
        q = q.filter(extract("month", Transaction.date) == month)
    if year:
        q = q.filter(extract("year", Transaction.date) == year)
    if account_id:
        q = q.filter(Transaction.account_id == account_id)
    if owner:
        q = q.join(Account).filter(Account.owner == owner)
    if account_type:
        q = q.join(Account).filter(Account.account_type == account_type)
    if category_id is not None:
        q = q.filter(Transaction.category_id == category_id)
    if flagged_only:
        q = q.filter(Transaction.is_flagged == True)
    return q.order_by(Transaction.date.desc()).offset(skip).limit(limit).all()


@router.put("/{txn_id}/category", response_model=TransactionOut)
def update_category(
    txn_id: int,
    payload: TransactionCategoryUpdate,
    db: Session = Depends(get_db),
):
    txn = _base_query(db).filter(Transaction.id == txn_id).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")

    if payload.category_id is not None:
        cat = db.query(Category).filter(Category.id == payload.category_id).first()
        if not cat:
            raise HTTPException(status_code=404, detail="Category not found")

    txn.category_id = payload.category_id
    txn.manual_override = True
    txn.is_flagged = False
    db.commit()
    db.refresh(txn)
    return txn


@router.put("/{txn_id}/merchant", response_model=TransactionOut)
def update_merchant(
    txn_id: int,
    payload: TransactionMerchantUpdate,
    db: Session = Depends(get_db),
):
    txn = _base_query(db).filter(Transaction.id == txn_id).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    txn.merchant = payload.merchant.strip() if payload.merchant else None
    db.commit()
    db.refresh(txn)
    return txn


@router.get("/summary")
def get_summary(
    month: int = Query(...),
    year: int = Query(...),
    owner: Optional[str] = Query(None),
    account_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """
    Returns aggregated summary for the given month/year.
    Also returns previous month for MoM comparison.
    """
    def _summary_for(m: int, y: int):
        q = db.query(Transaction).filter(
            extract("month", Transaction.date) == m,
            extract("year", Transaction.date) == y,
        )
        if owner:
            q = q.join(Account).filter(Account.owner == owner)
        if account_type:
            q = q.join(Account).filter(Account.account_type == account_type)
        txns = q.all()

        income   = sum(t.amount for t in txns if t.amount > 0)
        expenses = sum(t.amount for t in txns if t.amount < 0)
        net      = income + expenses
        rate     = (net / income * 100) if income > 0 else 0.0
        flagged  = sum(1 for t in txns if t.is_flagged)

        # Category breakdown
        cat_totals: dict = {}
        for t in txns:
            if t.amount >= 0:
                continue  # only break down expenses
            cname = t.category.name if t.category else "Uncategorized"
            color = t.category.color if t.category else "#555555"
            if cname not in cat_totals:
                cat_totals[cname] = {"total": 0.0, "count": 0, "color": color}
            cat_totals[cname]["total"] += t.amount
            cat_totals[cname]["count"] += 1

        total_exp = abs(expenses) or 1
        breakdown = [
            {
                "category_name": k,
                "total": v["total"],
                "count": v["count"],
                "color": v["color"],
                "percentage": abs(v["total"]) / total_exp * 100,
            }
            for k, v in cat_totals.items()
        ]
        breakdown.sort(key=lambda x: abs(x["total"]), reverse=True)

        return {
            "year": y,
            "month": m,
            "total_income": income,
            "total_expenses": expenses,
            "net_savings": net,
            "savings_rate": rate,
            "flagged_count": flagged,
            "transaction_count": len(txns),
            "category_breakdown": breakdown,
        }

    current = _summary_for(month, year)

    prev_month = month - 1 if month > 1 else 12
    prev_year  = year if month > 1 else year - 1
    previous   = _summary_for(prev_month, prev_year)

    def _pct_change(curr, prev):
        if prev == 0:
            return None
        return round((curr - prev) / abs(prev) * 100, 1)

    mom_income  = _pct_change(current["total_income"],   previous["total_income"])
    mom_expense = _pct_change(current["total_expenses"], previous["total_expenses"])
    mom_savings = _pct_change(current["net_savings"],    previous["net_savings"])

    # Trailing 6-month trend
    trend = []
    for offset in range(5, -1, -1):
        om = month - offset
        oy = year
        while om <= 0:
            om += 12
            oy -= 1
        s = _summary_for(om, oy)
        trend.append({
            "year": s["year"],
            "month": s["month"],
            "total_income": s["total_income"],
            "total_expenses": s["total_expenses"],
            "net_savings": s["net_savings"],
            "savings_rate": s["savings_rate"],
        })

    return {
        "current": current,
        "previous": previous,
        "mom_income_pct": mom_income,
        "mom_expense_pct": mom_expense,
        "mom_savings_pct": mom_savings,
        "monthly_trend": trend,
    }
