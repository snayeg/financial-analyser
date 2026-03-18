"""
PDF bank-statement parser.
Tries three strategies in order:
  1. Table extraction via pdfplumber
  2. Line-by-line text regex parsing
Returns list of dicts: {date, description, amount, transaction_type}
"""
import re
import logging
from datetime import date
from typing import Optional
from dateutil import parser as dateutil_parser

_YEAR_IN_TEXT = re.compile(r'\b(19|20)\d{2}\b')
_ISO_DATE = re.compile(r'^\d{4}-\d{2}-\d{2}$')

import pdfplumber

logger = logging.getLogger(__name__)

# ── Date helpers ─────────────────────────────────────────────────────────────

DATE_RE = re.compile(
    r"""
    (?:
        \d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}   |  # 01/15/2024 or 01-15-24
        \d{4}[/\-]\d{2}[/\-]\d{2}           |  # 2024-01-15
        \d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\.?(?:\s+\d{4})? |  # 01 Jan or 01 Jan 2024 (FNB/ABSA)
        (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\.?\s+\d{1,2},?\s+\d{4} |
        (?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4} |
        (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\.?\s+\d{1,2}(?!\s*,?\s*\d{4})
    )
    """,
    re.VERBOSE | re.IGNORECASE,
)

AMOUNT_RE = re.compile(
    r"[-+]?\$?\s*[\d,]+\.\d{2}(?:\s*(?:Cr|Dr))?",
    re.IGNORECASE,
)


def _parse_date(text: str, ref_year: int = None) -> Optional[date]:
    if ref_year is None:
        ref_year = date.today().year
    text = text.strip()
    try:
        # ISO format (YYYY-MM-DD) is unambiguous — parse directly to avoid
        # dayfirst=True misinterpreting e.g. 2026-01-04 as April 1
        if _ISO_DATE.match(text):
            return date.fromisoformat(text)
        # All other formats: dayfirst=True for South African DD/MM/YYYY
        d = dateutil_parser.parse(text, dayfirst=True)
        # Only override the year if the original text contained no 4-digit year
        if not _YEAR_IN_TEXT.search(text):
            d = d.replace(year=ref_year)
        return d.date()
    except Exception:
        return None


def _parse_amount(text: str) -> Optional[float]:
    if not text:
        return None
    clean = text.strip()
    # Cr/Dr suffix used by FNB, ABSA, Standard Bank etc.
    # Cr = credit (positive income), Dr = debit (negative expense)
    cr_dr_sign = None
    m = re.search(r'\s*(Cr|Dr)$', clean, re.IGNORECASE)
    if m:
        cr_dr_sign = 1 if m.group(1).lower() == 'cr' else -1
        clean = clean[:m.start()].strip()
    # Parentheses = negative; strip them first so currency prefix is exposed
    negative = False
    if clean.startswith("(") and clean.endswith(")"):
        negative = True
        clean = clean[1:-1].strip()
    # Strip currency prefix (R = South African Rand, and other common symbols)
    clean = re.sub(r'^[R$£€¥]\s*', '', clean)
    clean = clean.replace(",", "").replace(" ", "").strip()
    try:
        val = float(clean)
        if cr_dr_sign is not None:
            return cr_dr_sign * abs(val)
        return -val if negative else val
    except ValueError:
        return None


def _table_uses_cr_dr(table: list) -> bool:
    """Return True if any cell in the table has a Cr/Dr suffix (FNB, ABSA, etc.)."""
    for row in table[1:]:
        for cell in row or []:
            if cell and re.search(r'\d\s*(Cr|Dr)\s*$', str(cell).strip(), re.IGNORECASE):
                return True
    return False


def _infer_transaction_type(amount: float, description: str) -> str:
    if amount > 0:
        return "credit"
    return "debit"


# ── Strategy 1: table extraction ─────────────────────────────────────────────

def _score_header(headers: list[str]) -> dict:
    """Map column indices to roles based on header text."""
    mapping = {"date": None, "description": None, "amount": None,
               "debit": None, "credit": None, "balance": None}
    for i, h in enumerate(headers):
        hl = (h or "").lower().strip()
        if re.search(r"date", hl):
            mapping["date"] = i
        elif re.search(r"description|details|memo|narrative|transaction", hl):
            mapping["description"] = i
        elif re.search(r"^amount$|withdrawal.*deposit|transaction amount", hl):
            mapping["amount"] = i
        elif re.search(r"debit|withdrawal|charge|payment", hl):
            mapping["debit"] = i
        elif re.search(r"credit|deposit|addition", hl):
            mapping["credit"] = i
        elif re.search(r"balance|running", hl):
            mapping["balance"] = i
    return mapping


def _extract_from_tables(pages) -> list[dict]:
    rows = []
    ref_year = date.today().year
    for page in pages:
        for table in page.extract_tables():
            if not table or len(table) < 2:
                continue
            # First row = header
            headers = [str(c) if c else "" for c in table[0]]
            mapping = _score_header(headers)
            if mapping["date"] is None:
                continue  # can't use this table

            # Detect FNB/ABSA/Standard Bank Cr/Dr suffix convention
            uses_cr_dr = _table_uses_cr_dr(table)

            for row in table[1:]:
                if not row:
                    continue
                row = [str(c).strip() if c else "" for c in row]

                raw_date = row[mapping["date"]] if mapping["date"] < len(row) else ""
                raw_desc = row[mapping["description"]] if mapping["description"] is not None and mapping["description"] < len(row) else ""

                parsed_date = _parse_date(raw_date, ref_year)
                if not parsed_date:
                    continue
                ref_year = parsed_date.year  # update rolling year

                # Determine amount
                amount = None
                if mapping["amount"] is not None and mapping["amount"] < len(row):
                    raw_amount_cell = row[mapping["amount"]]
                    amount = _parse_amount(raw_amount_cell)
                    # In Cr/Dr convention, a plain number (no suffix) = debit → negative
                    if amount is not None and uses_cr_dr:
                        if not re.search(r'\b(Cr|Dr)\b', raw_amount_cell, re.IGNORECASE):
                            amount = -abs(amount)

                if amount is None:
                    debit = _parse_amount(row[mapping["debit"]]) if mapping["debit"] is not None and mapping["debit"] < len(row) else None
                    credit = _parse_amount(row[mapping["credit"]]) if mapping["credit"] is not None and mapping["credit"] < len(row) else None
                    if debit is not None and debit != 0:
                        amount = -abs(debit)
                    elif credit is not None and credit != 0:
                        amount = abs(credit)

                if amount is None or not raw_desc:
                    continue

                rows.append({
                    "date": parsed_date,
                    "description": raw_desc,
                    "amount": amount,
                    "transaction_type": _infer_transaction_type(amount, raw_desc),
                })

    return rows


# ── Strategy 2: line-by-line text parsing ────────────────────────────────────

def _extract_from_text(pages) -> list[dict]:
    """
    Collect all text, then try to extract lines that look like:
        <date>  <description>  <amount>
    """
    all_text = "\n".join(page.extract_text() or "" for page in pages)
    # Detect FNB/ABSA/Standard Bank Cr/Dr convention from whole-document text
    uses_cr_dr = bool(re.search(r'\d\s*Cr\b', all_text, re.IGNORECASE))
    lines = all_text.splitlines()
    rows = []
    ref_year = date.today().year

    for line in lines:
        line = line.strip()
        if not line:
            continue

        date_match = DATE_RE.search(line)
        if not date_match:
            continue

        parsed_date = _parse_date(date_match.group(), ref_year)
        if not parsed_date:
            continue
        ref_year = parsed_date.year

        # Find all amounts on this line
        amounts = AMOUNT_RE.findall(line)
        if not amounts:
            continue

        # Last amount is usually the transaction amount (not balance)
        # If there are 2 amounts the second might be balance; take first
        raw_amount_str = amounts[0]
        amount = _parse_amount(raw_amount_str)
        if amount is None:
            continue
        # In Cr/Dr convention, a plain number (no suffix) = debit → negative
        if uses_cr_dr and not re.search(r'\b(Cr|Dr)\b', raw_amount_str, re.IGNORECASE):
            amount = -abs(amount)

        # Description: everything between date and first amount
        before_amount = line[: line.find(raw_amount_str)].strip()
        description = before_amount[date_match.end():].strip()
        if not description:
            description = line[date_match.end(): line.find(raw_amount_str)].strip()
        if not description:
            description = "(see statement)"

        rows.append({
            "date": parsed_date,
            "description": description,
            "amount": amount,
            "transaction_type": _infer_transaction_type(amount, description),
        })

    return rows


# ── Public API ────────────────────────────────────────────────────────────────

def parse_pdf(file_path: str) -> list[dict]:
    """
    Parse a bank-statement PDF.
    Returns list of transaction dicts (may be empty on failure).
    """
    try:
        with pdfplumber.open(file_path) as pdf:
            pages = pdf.pages

            # Strategy 1
            rows = _extract_from_tables(pages)
            if rows:
                logger.info(f"PDF table-parse: {len(rows)} rows from {file_path}")
                return rows

            # Strategy 2
            rows = _extract_from_text(pages)
            if rows:
                logger.info(f"PDF text-parse: {len(rows)} rows from {file_path}")
                return rows

    except Exception as exc:
        logger.error(f"PDF parse failed for {file_path}: {exc}")

    return []
