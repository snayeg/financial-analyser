from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import extract

from database import get_db
from models import Transaction, Account, Category, Settings
from services.recurring_detector import get_recurring_summary
from services import gemini_client

router = APIRouter(prefix="/api/insights", tags=["insights"])


def _get_setting(db: Session, key: str, default=None):
    row = db.query(Settings).filter(Settings.key == key).first()
    return row.value if row else default


@router.get("/")
def get_insights(
    month: int = Query(...),
    year: int = Query(...),
    owner: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    def _txns(m, y):
        q = db.query(Transaction).filter(
            extract("month", Transaction.date) == m,
            extract("year", Transaction.date) == y,
        )
        if owner:
            q = q.join(Account).filter(Account.owner == owner)
        return q.all()

    curr_txns = _txns(month, year)

    prev_month = month - 1 if month > 1 else 12
    prev_year  = year if month > 1 else year - 1
    prev_txns  = _txns(prev_month, prev_year)

    insights = []

    # ── 1. Savings rate vs benchmark ─────────────────────────────────────────
    target_rate = float(_get_setting(db, "target_savings_rate", "20"))
    income  = sum(t.amount for t in curr_txns if t.amount > 0) or 1
    expense = abs(sum(t.amount for t in curr_txns if t.amount < 0))
    net     = income - expense
    rate    = (net / income) * 100

    if rate >= target_rate:
        insights.append(
            f"Savings rate is {rate:.1f}% — above your {target_rate:.0f}% target. Well done!"
        )
    else:
        insights.append(
            f"Savings rate is {rate:.1f}% — below your {target_rate:.0f}% target. "
            f"You need to save an additional R {(target_rate / 100 * income) - net:,.0f} to hit the goal."
        )

    # ── 2. Top spending category ─────────────────────────────────────────────
    cat_totals: dict = {}
    for t in curr_txns:
        if t.amount >= 0:
            continue
        cname = t.category.name if t.category else "Uncategorized"
        cat_totals[cname] = cat_totals.get(cname, 0) + abs(t.amount)
    if cat_totals:
        top_cat = max(cat_totals, key=cat_totals.get)
        insights.append(
            f"Largest expense category: {top_cat} at R {cat_totals[top_cat]:,.2f} "
            f"({cat_totals[top_cat] / expense * 100:.1f}% of total spending)."
        )

    # ── 3. MoM expense comparison (by category) ──────────────────────────────
    prev_cat: dict = {}
    for t in prev_txns:
        if t.amount >= 0:
            continue
        cname = t.category.name if t.category else "Uncategorized"
        prev_cat[cname] = prev_cat.get(cname, 0) + abs(t.amount)

    for cat, curr_amt in cat_totals.items():
        prev_amt = prev_cat.get(cat, 0)
        if prev_amt > 0:
            pct = (curr_amt - prev_amt) / prev_amt * 100
            if abs(pct) >= 15:
                direction = "up" if pct > 0 else "down"
                insights.append(
                    f"{cat} spending is {direction} {abs(pct):.0f}% vs last month "
                    f"(R {curr_amt:,.0f} vs R {prev_amt:,.0f})."
                )
                if len(insights) >= 6:
                    break

    # ── 4. Flagged transactions ───────────────────────────────────────────────
    flagged = [t for t in curr_txns if t.is_flagged]
    if flagged:
        insights.append(
            f"{len(flagged)} transaction(s) need category review — "
            f"totalling R {sum(abs(t.amount) for t in flagged):,.2f}."
        )

    # ── 5. Income vs last month ───────────────────────────────────────────────
    curr_inc = sum(t.amount for t in curr_txns if t.amount > 0)
    prev_inc = sum(t.amount for t in prev_txns if t.amount > 0)
    if prev_inc > 0:
        pct = (curr_inc - prev_inc) / prev_inc * 100
        if abs(pct) >= 5:
            direction = "increased" if pct > 0 else "decreased"
            insights.append(
                f"Total income {direction} by {abs(pct):.1f}% vs last month "
                f"(R {curr_inc:,.0f} vs R {prev_inc:,.0f})."
            )

    # ── 6. Largest single expense ────────────────────────────────────────────
    expenses = [t for t in curr_txns if t.amount < 0]
    if expenses:
        biggest = min(expenses, key=lambda t: t.amount)
        insights.append(
            f"Largest single expense: {biggest.description[:40]} on {biggest.date} "
            f"— R {abs(biggest.amount):,.2f}."
        )

    return {"insights": insights[:6]}  # cap at 6 bullets


def _build_financial_context(
    month: int, year: int, owner: Optional[str], db: Session
) -> str:
    """Build a text summary of the month's finances to pass to Gemini."""
    MONTH_NAMES = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

    def _txns(m, y):
        q = db.query(Transaction).filter(
            extract("month", Transaction.date) == m,
            extract("year", Transaction.date) == y,
        )
        if owner:
            q = q.join(Account).filter(Account.owner == owner)
        return q.all()

    txns = _txns(month, year)
    if not txns:
        return ""

    prev_m = month - 1 if month > 1 else 12
    prev_y = year if month > 1 else year - 1
    prev_txns = _txns(prev_m, prev_y)

    income   = sum(t.amount for t in txns if t.amount > 0)
    expenses = abs(sum(t.amount for t in txns if t.amount < 0))
    net      = income - expenses
    rate     = (net / income * 100) if income > 0 else 0

    prev_income   = sum(t.amount for t in prev_txns if t.amount > 0)
    prev_expenses = abs(sum(t.amount for t in prev_txns if t.amount < 0))

    cat_totals: dict = {}
    for t in txns:
        if t.amount >= 0:
            continue
        cname = t.category.name if t.category else "Uncategorized"
        cat_totals[cname] = cat_totals.get(cname, 0) + abs(t.amount)
    top_cats = sorted(cat_totals.items(), key=lambda x: x[1], reverse=True)[:5]

    target_rate = float(_get_setting(db, "target_savings_rate", "20"))

    # Merchant-level spending summary
    merchant_totals: dict = {}
    for t in txns:
        if t.amount >= 0:
            continue
        key = t.merchant or t.description[:40]
        merchant_totals[key] = merchant_totals.get(key, 0) + abs(t.amount)
    top_merchants = sorted(merchant_totals.items(), key=lambda x: x[1], reverse=True)[:20]

    lines = [
        f"Month: {MONTH_NAMES[month-1]} {year}",
        f"Total income: R{income:,.0f}",
        f"Total expenses: R{expenses:,.0f}",
        f"Net savings: R{net:,.0f}",
        f"Savings rate: {rate:.1f}% (target: {target_rate:.0f}%)",
    ]
    if prev_income > 0:
        lines.append(f"Previous month income: R{prev_income:,.0f}, expenses: R{prev_expenses:,.0f}")
    if top_cats:
        lines.append("Top expense categories: " + ", ".join(f"{c} R{v:,.0f}" for c, v in top_cats))
    if top_merchants:
        lines.append("Spending by merchant: " + ", ".join(f"{m} R{v:,.0f}" for m, v in top_merchants))

    return "\n".join(lines)


@router.get("/narrative")
def get_narrative(
    month: int = Query(...),
    year: int = Query(...),
    owner: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    context = _build_financial_context(month, year, owner, db)
    if not context:
        return {"narrative": ""}

    prompt = f"""You are a personal finance advisor reviewing a client's monthly finances.
Write a concise 2-3 sentence narrative summary in plain English — conversational but insightful.
Mention the savings rate vs target, note any standout spending category, and give one actionable observation.
Do not use bullet points. Do not use markdown. Just plain prose.

Financial data:
{context}"""

    narrative = gemini_client.generate(prompt)

    if not narrative:
        # Fallback: build a plain-text sentence from the numbers
        txns = db.query(Transaction).filter(
            extract("month", Transaction.date) == month,
            extract("year", Transaction.date) == year,
        ).all()
        if owner:
            txns = [t for t in txns if True]  # already filtered above via context
        income   = sum(t.amount for t in txns if t.amount > 0)
        expenses = abs(sum(t.amount for t in txns if t.amount < 0))
        net      = income - expenses
        rate     = (net / income * 100) if income > 0 else 0
        target   = float(_get_setting(db, "target_savings_rate", "20"))
        status   = "above" if rate >= target else "below"
        narrative = (
            f"Savings rate this month is {rate:.1f}%, {status} your {target:.0f}% target. "
            f"Total income was R{income:,.0f} with R{expenses:,.0f} in expenses, "
            f"leaving R{net:,.0f} in net savings."
        )

    return {"narrative": narrative}


@router.get("/recurring")
def get_recurring(
    month: int = Query(...),
    year: int = Query(...),
    owner: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    return get_recurring_summary(db, month, year, owner)
