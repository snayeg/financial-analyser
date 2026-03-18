import os
import uuid
import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from database import get_db
from models import Statement, Transaction, Account, Category
from schemas import StatementOut
from services.pdf_parser import parse_pdf
from services.categorizer import categorize, CONFIDENCE_THRESHOLD, INCOME_CATEGORIES
from services.recurring_detector import run_detection
from services.merchant_cleaner import clean_merchant

logger = logging.getLogger(__name__)

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

router = APIRouter(prefix="/api/statements", tags=["statements"])


def _get_or_create_category(db: Session, name: str, is_income: bool) -> Category:
    cat = db.query(Category).filter(Category.name == name).first()
    if not cat:
        cat = Category(name=name, is_income=is_income)
        db.add(cat)
        db.flush()
    return cat


@router.get("/", response_model=list[StatementOut])
def list_statements(db: Session = Depends(get_db)):
    return db.query(Statement).order_by(Statement.upload_date.desc()).all()


@router.post("/upload", response_model=StatementOut, status_code=201)
async def upload_statement(
    file: UploadFile = File(...),
    account_id: int = Form(...),
    db: Session = Depends(get_db),
):
    # Validate account
    account = db.query(Account).filter(Account.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    # Save file
    ext = os.path.splitext(file.filename or "statement.pdf")[1] or ".pdf"
    stored_name = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, stored_name)

    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    # Create statement record (month/year set after parsing)
    stmt = Statement(
        filename=stored_name,
        original_filename=file.filename,
        account_id=account_id,
        status="pending",
    )
    db.add(stmt)
    db.commit()
    db.refresh(stmt)

    # Parse PDF
    try:
        rows = parse_pdf(file_path)

        # Build dedup set from all existing transactions for this account
        existing = db.query(Transaction).filter(Transaction.account_id == account_id).all()
        existing_set = {
            (str(t.date), t.description.strip().lower(), round(t.amount, 2))
            for t in existing
        }

        count = 0
        skipped = 0
        dates = []

        for row in rows:
            key = (str(row["date"]), row["description"].strip().lower(), round(row["amount"], 2))
            if key in existing_set:
                skipped += 1
                continue

            # Track the date range
            dates.append(row["date"])
            # Add to dedup set so within-file duplicates are also caught
            existing_set.add(key)

            cat_name, confidence = categorize(row["description"], row["amount"], db=db)
            cat = None
            if cat_name and confidence >= CONFIDENCE_THRESHOLD:
                cat = _get_or_create_category(db, cat_name, cat_name in INCOME_CATEGORIES)

            txn = Transaction(
                account_id=account_id,
                statement_id=stmt.id,
                date=row["date"],
                description=row["description"],
                raw_description=row["description"],
                merchant=clean_merchant(row["description"]),
                amount=row["amount"],
                transaction_type=row.get("transaction_type"),
                category_id=cat.id if cat else None,
                confidence_score=confidence,
                is_flagged=(confidence < CONFIDENCE_THRESHOLD),
                manual_override=False,
            )
            db.add(txn)
            count += 1

        # Auto-detect date range and statement month/year
        date_from = min(dates) if dates else None
        date_to   = max(dates) if dates else None

        stmt.status = "parsed"
        stmt.parsed_at = datetime.utcnow()
        stmt.transaction_count = count
        stmt.skipped_count = skipped
        stmt.date_from = date_from
        stmt.date_to   = date_to
        stmt.statement_month = date_from.month if date_from else None
        stmt.statement_year  = date_from.year  if date_from else None

        db.commit()
        db.refresh(stmt)
        logger.info(f"Parsed {count} transactions (skipped {skipped} dupes) from {file.filename}")

        # Re-run recurring detection for this account
        run_detection(db, account_id=account_id)

    except Exception as exc:
        logger.error(f"Parse error: {exc}")
        stmt.status = "error"
        stmt.error_message = str(exc)
        db.commit()
        db.refresh(stmt)

    return stmt


@router.delete("/{stmt_id}", status_code=204)
def delete_statement(stmt_id: int, db: Session = Depends(get_db)):
    stmt = db.query(Statement).filter(Statement.id == stmt_id).first()
    if not stmt:
        raise HTTPException(status_code=404, detail="Statement not found")
    # Delete file from disk
    try:
        fp = os.path.join(UPLOAD_DIR, stmt.filename)
        if os.path.exists(fp):
            os.remove(fp)
    except Exception:
        pass
    db.delete(stmt)
    db.commit()
