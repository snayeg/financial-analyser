from typing import Optional
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy import extract

from database import get_db
from models import Transaction, Account
from services.report_generator import generate_report
from routers.transactions import get_summary as _get_summary_fn
from routers.insights import get_insights as _get_insights_fn

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/export")
def export_pdf(
    month: int = Query(...),
    year: int = Query(...),
    owner: Optional[str] = Query(None),
    account_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    # Gather data
    summary_data = _get_summary_fn(month=month, year=year, owner=owner,
                                   account_type=account_type, db=db)
    insights_data = _get_insights_fn(month=month, year=year, owner=owner, db=db)

    q = db.query(Transaction).filter(
        extract("month", Transaction.date) == month,
        extract("year", Transaction.date) == year,
    )
    if owner:
        q = q.join(Account).filter(Account.owner == owner)
    if account_type:
        q = q.join(Account).filter(Account.account_type == account_type)

    txns = []
    for t in q.all():
        txns.append({
            "date": str(t.date),
            "description": t.description,
            "amount": t.amount,
            "category_name": t.category.name if t.category else None,
        })

    pdf_bytes = generate_report(
        summary=summary_data["current"],
        transactions=txns,
        insights=insights_data["insights"],
        month=month,
        year=year,
    )

    from datetime import datetime
    month_str = datetime(year, month, 1).strftime("%B_%Y")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="finance_report_{month_str}.pdf"'
        },
    )
