from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Date, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class Settings(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String, unique=True, nullable=False, index=True)
    value = Column(Text)
    description = Column(String)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    # 'checking', 'savings', 'home_loan', 'car_loan'
    account_type = Column(String, nullable=False)
    # 'me', 'wife', 'joint'
    owner = Column(String, nullable=False)
    bank_name = Column(String)
    account_number_last4 = Column(String)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    statements = relationship("Statement", back_populates="account")
    transactions = relationship("Transaction", back_populates="account")


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    parent_category = Column(String)  # e.g. 'Income', 'Food', 'Housing'
    color = Column(String, default="#555555")
    is_income = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    transactions = relationship("Transaction", back_populates="category")


class Statement(Base):
    __tablename__ = "statements"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)        # stored filename on disk
    original_filename = Column(String)               # original upload name
    account_id = Column(Integer, ForeignKey("accounts.id"))
    statement_month = Column(Integer)
    statement_year = Column(Integer)
    upload_date = Column(DateTime, default=datetime.utcnow)
    parsed_at = Column(DateTime)
    # 'pending', 'parsed', 'error'
    status = Column(String, default="pending")
    error_message = Column(String)
    transaction_count = Column(Integer, default=0)
    skipped_count = Column(Integer, default=0)   # duplicates detected & skipped
    date_from = Column(Date, nullable=True)       # earliest transaction date
    date_to = Column(Date, nullable=True)         # latest transaction date

    account = relationship("Account", back_populates="statements")
    transactions = relationship("Transaction", back_populates="statement", cascade="all, delete-orphan")


class MerchantCache(Base):
    """
    Stores Gemini's category decisions so the same merchant/description
    is never sent to the AI twice.
    """
    __tablename__ = "merchant_cache"

    id = Column(Integer, primary_key=True, index=True)
    # normalised key derived from the raw description
    cache_key = Column(String, unique=True, nullable=False, index=True)
    # original description for debugging
    raw_description = Column(String)
    category_name = Column(String, nullable=True)
    confidence_score = Column(Float, default=0.0)
    source = Column(String, default="gemini")   # 'gemini' | 'keyword'
    created_at = Column(DateTime, default=datetime.utcnow)


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id"))
    statement_id = Column(Integer, ForeignKey("statements.id"))
    date = Column(Date, nullable=False)
    description = Column(String, nullable=False)
    raw_description = Column(String)
    # positive = income / credit, negative = expense / debit
    amount = Column(Float, nullable=False)
    # 'credit', 'debit'
    transaction_type = Column(String)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    # 0.0 – 1.0
    confidence_score = Column(Float, default=0.0)
    # True if confidence < threshold → needs review
    is_flagged = Column(Boolean, default=False)
    # Clean merchant name (auto-populated, user-editable)
    merchant = Column(String, nullable=True)
    # True if user manually chose a category
    manual_override = Column(Boolean, default=False)
    notes = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    # Recurring detection
    is_recurring = Column(Boolean, default=False)
    recurrence_type = Column(String, nullable=True)  # 'fixed' | 'variable'

    account = relationship("Account", back_populates="transactions")
    statement = relationship("Statement", back_populates="transactions")
    category = relationship("Category", back_populates="transactions")
