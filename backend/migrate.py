"""
One-off migration: add columns introduced after initial DB creation.
Safe to run multiple times — skips columns that already exist.
Run from the backend/ directory:
    python migrate.py
"""
import sqlite3, os

DB = os.path.join(os.path.dirname(__file__), "finance_app.db")

migrations = [
    "ALTER TABLE statements ADD COLUMN skipped_count INTEGER DEFAULT 0",
    "ALTER TABLE statements ADD COLUMN date_from DATE",
    "ALTER TABLE statements ADD COLUMN date_to DATE",
    "ALTER TABLE merchant_cache ADD COLUMN source TEXT DEFAULT 'gemini'",
]

con = sqlite3.connect(DB)
for sql in migrations:
    try:
        con.execute(sql)
        print(f"  added: {sql.split('ADD COLUMN')[1].strip()}")
    except sqlite3.OperationalError as e:
        print(f"  skip : {e}")
con.commit()
con.close()
print("Migration complete.")
