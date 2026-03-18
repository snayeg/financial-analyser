"""
Detects recurring transactions by grouping normalized merchant keys across months.
Tags transactions with is_recurring and recurrence_type ('fixed' | 'variable').
"""
import re
import math
from collections import defaultdict
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import extract

from models import Transaction, Account

# A merchant is recurring if it appears in this many distinct months
MIN_OCCURRENCES = 3
# Coefficient of variation below this → amounts are consistent enough to be "fixed"
FIXED_CV_THRESHOLD = 0.08


def _normalize(description: str) -> str:
    """Strip noise from transaction descriptions to group the same merchant."""
    s = description.upper().strip()
    s = re.sub(r"\b\d{6,}\b", "", s)           # card/ref numbers
    s = re.sub(r"\b\d{2}[/-]\d{2}([/-]\d{2,4})?\b", "", s)  # dates
    s = re.sub(r"\b(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\b", "", s)
    s = re.sub(r"\*+\d+", "", s)               # *1234 card suffixes
    s = re.sub(r"\s+", " ", s).strip()
    return s[:50]


def run_detection(db: Session, account_id: Optional[int] = None) -> None:
    """
    Analyse expense transactions and tag recurring ones.
    If account_id is given, only re-analyse that account's transactions.
    """
    q = db.query(Transaction).filter(Transaction.amount < 0)
    if account_id is not None:
        q = q.filter(Transaction.account_id == account_id)
    txns = q.all()

    # Group: norm_key → month_key → [abs amounts]
    groups: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    txn_index: dict[str, list[Transaction]] = defaultdict(list)

    for t in txns:
        key = _normalize(t.description)
        month_key = f"{t.date.year}-{t.date.month:02d}"
        groups[key][month_key].append(abs(t.amount))
        txn_index[key].append(t)

    for key, months_dict in groups.items():
        n_months = len(months_dict)
        is_recurring = n_months >= MIN_OCCURRENCES

        if is_recurring:
            all_amounts = [a for amts in months_dict.values() for a in amts]
            mean = sum(all_amounts) / len(all_amounts)
            variance = sum((a - mean) ** 2 for a in all_amounts) / len(all_amounts)
            cv = math.sqrt(variance) / mean if mean > 0 else 0
            recurrence_type = "fixed" if cv < FIXED_CV_THRESHOLD else "variable"
        else:
            recurrence_type = None

        for t in txn_index[key]:
            t.is_recurring = is_recurring
            t.recurrence_type = recurrence_type

    db.commit()


def get_recurring_summary(
    db: Session,
    month: int,
    year: int,
    owner: Optional[str] = None,
) -> dict:
    """Return fixed/variable totals and itemised lists for the given month."""
    q = (
        db.query(Transaction)
        .filter(
            Transaction.amount < 0,
            Transaction.is_recurring == True,
            extract("month", Transaction.date) == month,
            extract("year", Transaction.date) == year,
        )
    )
    if owner:
        q = q.join(Account).filter(Account.owner == owner)
    txns = q.all()

    fixed_txns    = [t for t in txns if t.recurrence_type == "fixed"]
    variable_txns = [t for t in txns if t.recurrence_type == "variable"]

    def _items(txn_list: list[Transaction]) -> list[dict]:
        by_merchant: dict[str, list[Transaction]] = defaultdict(list)
        for t in txn_list:
            by_merchant[_normalize(t.description)].append(t)
        items = []
        for ts in by_merchant.values():
            items.append({
                "description": ts[0].description[:45],
                "total": round(abs(sum(t.amount for t in ts)), 2),
                "count": len(ts),
            })
        items.sort(key=lambda x: x["total"], reverse=True)
        return items

    return {
        "fixed_total":    round(abs(sum(t.amount for t in fixed_txns)), 2),
        "variable_total": round(abs(sum(t.amount for t in variable_txns)), 2),
        "fixed_items":    _items(fixed_txns),
        "variable_items": _items(variable_txns),
    }
