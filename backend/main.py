"""
Personal Finance Dashboard — FastAPI backend
Run with: uvicorn main:app --reload --port 8000
"""
import logging
import os
from pathlib import Path
from contextlib import asynccontextmanager

# Load .env from the backend directory before anything else (no dependencies needed)
_env_path = Path(__file__).parent / ".env"
if _env_path.exists():
    for _line in _env_path.read_text().splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _, _v = _line.partition("=")
            os.environ.setdefault(_k.strip(), _v.strip())

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import text
from database import engine, Base, SessionLocal
from models import Category   # ensure all models imported before create_all

# Routers
from routers import accounts, categories, statements, transactions, insights, reports, settings as settings_router, chat

logging.basicConfig(level=logging.INFO)

# ── Default categories seed ───────────────────────────────────────────────────
DEFAULT_CATEGORIES = [
    # Income
    ("Salary/Income",       "Income",        "#00ff88", True),
    ("Transfers In",        "Income",        "#33ffaa", True),
    ("Dividends/Interest",  "Income",        "#66ffcc", True),
    ("Refund",              "Income",        "#99ffdd", True),
    # Food
    ("Groceries",           "Food",          "#f59e0b", False),
    ("Dining Out",          "Food",          "#f97316", False),
    ("Food Delivery",       "Food",          "#ef4444", False),
    # Transport
    ("Gas/Fuel",            "Transport",     "#3b82f6", False),
    ("Rideshare",           "Transport",     "#60a5fa", False),
    ("Public Transit",      "Transport",     "#93c5fd", False),
    ("Vehicle Payment",     "Transport",     "#1d4ed8", False),
    ("Auto Insurance",      "Transport",     "#2563eb", False),
    ("Parking",             "Transport",     "#7c3aed", False),
    ("Auto Maintenance",    "Transport",     "#6d28d9", False),
    # Housing
    ("Rent/Mortgage",       "Housing",       "#10b981", False),
    ("Home Insurance",      "Housing",       "#34d399", False),
    ("HOA Fees",            "Housing",       "#6ee7b7", False),
    ("Home Maintenance",    "Housing",       "#059669", False),
    # Utilities
    ("Electric",            "Utilities",     "#eab308", False),
    ("Gas Utility",         "Utilities",     "#facc15", False),
    ("Water/Sewer",         "Utilities",     "#fde047", False),
    ("Internet",            "Utilities",     "#a3e635", False),
    ("Phone",               "Utilities",     "#84cc16", False),
    ("Streaming",           "Utilities",     "#65a30d", False),
    ("Subscriptions",       "Utilities",     "#818cf8", False),
    # Healthcare
    ("Medical",             "Healthcare",    "#ec4899", False),
    ("Pharmacy",            "Healthcare",    "#f472b6", False),
    ("Health Insurance",    "Healthcare",    "#fb7185", False),
    ("Dental",              "Healthcare",    "#f43f5e", False),
    ("Vision",              "Healthcare",    "#e11d48", False),
    # Shopping
    ("Clothing",            "Shopping",      "#8b5cf6", False),
    ("Online Shopping",     "Shopping",      "#a78bfa", False),
    ("Electronics",         "Shopping",      "#c4b5fd", False),
    ("General Shopping",    "Shopping",      "#7c3aed", False),
    # Entertainment
    ("Entertainment",       "Entertainment", "#f59e0b", False),
    ("Gym/Fitness",         "Entertainment", "#fbbf24", False),
    ("Gaming",              "Entertainment", "#fcd34d", False),
    # Travel
    ("Flights",             "Travel",        "#0ea5e9", False),
    ("Hotels",              "Travel",        "#38bdf8", False),
    ("Travel",              "Travel",        "#7dd3fc", False),
    # Personal Care
    ("Personal Care",       "Personal",      "#d946ef", False),
    # Education
    ("Education",           "Education",     "#6366f1", False),
    # Financial
    ("Bank Fees",           "Financial",     "#6b7280", False),
    ("Transfers Out",       "Financial",     "#9ca3af", False),
    ("Investments",         "Financial",     "#4ade80", False),
    ("Savings Transfer",    "Financial",     "#22c55e", False),
    ("Credit Card Payment", "Financial",     "#f87171", False),
    ("Loan Payment",        "Financial",     "#fca5a5", False),
    # Kids & Family
    ("Childcare",           "Family",        "#fb923c", False),
    ("Pet Care",            "Family",        "#fdba74", False),
    ("Family",              "Family",        "#f472b6", False),
    # Government
    ("Taxes",               "Government",    "#64748b", False),
    ("Government Fees",     "Government",    "#94a3b8", False),
    # Misc
    ("Charity/Donations",   "Misc",          "#a8a29e", False),
    ("ATM/Cash",            "Misc",          "#78716c", False),
    ("Check",               "Misc",          "#57534e", False),
    ("Uncategorized",       "Misc",          "#374151", False),
]


def _run_migrations(conn):
    """Add columns that didn't exist in the initial schema (idempotent)."""
    migrations = [
        "ALTER TABLE statements ADD COLUMN skipped_count INTEGER DEFAULT 0",
        "ALTER TABLE statements ADD COLUMN date_from DATE",
        "ALTER TABLE statements ADD COLUMN date_to DATE",
        "ALTER TABLE merchant_cache ADD COLUMN source TEXT DEFAULT 'gemini'",
        "ALTER TABLE transactions ADD COLUMN is_recurring BOOLEAN DEFAULT 0",
        "ALTER TABLE transactions ADD COLUMN recurrence_type TEXT",
        "ALTER TABLE transactions ADD COLUMN merchant TEXT",
    ]
    for sql in migrations:
        try:
            conn.execute(text(sql))
        except Exception:
            pass  # column already exists — safe to ignore
    conn.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables
    Base.metadata.create_all(bind=engine)

    # Add any new columns to existing tables (idempotent)
    with engine.connect() as conn:
        _run_migrations(conn)

    # Seed default categories + run recurring detection on existing data
    db = SessionLocal()
    try:
        from models import Category as Cat
        for name, parent, color, is_income in DEFAULT_CATEGORIES:
            if not db.query(Cat).filter(Cat.name == name).first():
                db.add(Cat(name=name, parent_category=parent, color=color, is_income=is_income))
        db.commit()

        from services.recurring_detector import run_detection
        run_detection(db)
    finally:
        db.close()

    yield


app = FastAPI(
    title="Personal Finance Dashboard API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(accounts.router)
app.include_router(categories.router)
app.include_router(statements.router)
app.include_router(transactions.router)
app.include_router(insights.router)
app.include_router(reports.router)
app.include_router(settings_router.router)
app.include_router(chat.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
