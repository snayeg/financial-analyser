from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy.pool import StaticPool
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "finance_app.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

# StaticPool = single persistent connection shared across all requests.
# This avoids any concurrent-writer conflicts and is correct for SQLite.
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragmas(dbapi_conn, _record):
    """Configure SQLite for reliability on macOS (including iCloud Drive paths)."""
    cur = dbapi_conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL")        # WAL is safe for concurrent reads
    cur.execute("PRAGMA synchronous=NORMAL")       # fsync on checkpoints, not every write
    cur.execute("PRAGMA busy_timeout=30000")       # wait up to 30 s if locked
    cur.execute("PRAGMA cache_size=-32000")        # 32 MB page cache
    cur.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
