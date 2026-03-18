from typing import Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import extract

from database import get_db
from models import Transaction, Account, Settings
from routers.insights import _build_financial_context, _get_setting
from services import gemini_client

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatMessage(BaseModel):
    role: str   # 'user' | 'assistant'
    content: str


class ChatRequest(BaseModel):
    message: str
    month: int
    year: int
    owner: Optional[str] = None
    history: list[ChatMessage] = []


_SYSTEM_TEMPLATE = """You are a helpful personal finance assistant for a household finance dashboard called FINTERM.
You have access to the user's real financial data for the selected month shown below.
Answer questions conversationally and concisely. When referencing amounts use the same currency as the data.
If asked about something outside the provided data, say so honestly rather than guessing.
Do not use markdown headers. Keep responses brief — 2-4 sentences unless a longer answer is clearly needed.

Financial context for {month_name} {year}:
{context}"""

MONTH_NAMES = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]


@router.post("/")
def send_message(payload: ChatRequest, db: Session = Depends(get_db)):
    context = _build_financial_context(payload.month, payload.year, payload.owner, db)

    if not context:
        return {"reply": "No transaction data found for this period. Upload a bank statement first."}

    system_context = _SYSTEM_TEMPLATE.format(
        month_name=MONTH_NAMES[payload.month - 1],
        year=payload.year,
        context=context,
    )

    history = [{"role": m.role, "content": m.content} for m in payload.history]

    reply = gemini_client.chat(system_context, history, payload.message)

    if reply is None:
        return {
            "reply": (
                "Gemini is not available — make sure GOOGLE_API_KEY is set in your environment. "
                "You can still use the dashboard without it."
            )
        }

    return {"reply": reply}
