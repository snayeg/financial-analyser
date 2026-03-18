from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import Settings, MerchantCache
from schemas import SettingOut, SettingUpdate

router = APIRouter(prefix="/api/settings", tags=["settings"])

DEFAULT_SETTINGS = [
    ("target_savings_rate", "20",
     "Target savings rate as a percentage of income (e.g. 20 = 20%)"),
    ("salary_range_min", "0",
     "Minimum of your expected monthly income range"),
    ("salary_range_max", "0",
     "Maximum of your expected monthly income range"),
    ("owner_me_label", "Me",
     "Display name for 'me' owner"),
    ("owner_wife_label", "Wife",
     "Display name for 'wife' owner"),
    ("currency_symbol", "R",
     "Currency symbol"),
    ("flag_confidence_threshold", "0.60",
     "Transactions with auto-categorisation confidence below this are flagged"),
    ("gemini_model", "gemini-flash-lite-latest",
     "Gemini model used for AI categorisation (requires GOOGLE_API_KEY env var)"),
]


def _seed_defaults(db: Session):
    for key, value, desc in DEFAULT_SETTINGS:
        if not db.query(Settings).filter(Settings.key == key).first():
            db.add(Settings(key=key, value=value, description=desc))
    db.commit()


@router.get("/", response_model=list[SettingOut])
def list_settings(db: Session = Depends(get_db)):
    _seed_defaults(db)
    return db.query(Settings).order_by(Settings.key).all()


@router.put("/{key}", response_model=SettingOut)
def update_setting(key: str, payload: SettingUpdate, db: Session = Depends(get_db)):
    row = db.query(Settings).filter(Settings.key == key).first()
    if not row:
        row = Settings(key=key, value=payload.value)
        db.add(row)
    else:
        row.value = payload.value
    db.commit()
    db.refresh(row)
    return row


# ── Merchant cache endpoints ──────────────────────────────────────────────────

@router.get("/cache/merchants")
def list_merchant_cache(db: Session = Depends(get_db)):
    """Return the learned merchant→category cache entries."""
    rows = db.query(MerchantCache).order_by(MerchantCache.created_at.desc()).limit(500).all()
    return [
        {
            "id": r.id,
            "cache_key": r.cache_key,
            "raw_description": r.raw_description,
            "category_name": r.category_name,
            "confidence_score": r.confidence_score,
            "source": r.source,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.delete("/cache/merchants/{cache_id}", status_code=204)
def delete_cache_entry(cache_id: int, db: Session = Depends(get_db)):
    """Remove one entry so it gets re-classified next upload."""
    row = db.query(MerchantCache).filter(MerchantCache.id == cache_id).first()
    if row:
        db.delete(row)
        db.commit()


@router.delete("/cache/merchants", status_code=204)
def clear_merchant_cache(db: Session = Depends(get_db)):
    """Wipe the entire cache (will re-run Gemini on next upload)."""
    db.query(MerchantCache).delete()
    db.commit()
