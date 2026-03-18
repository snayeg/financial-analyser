"""
Shared Gemini client used by narrative generation and chat.
The categoriser has its own client (gemini-flash-lite); this one uses a
more capable model for open-ended text generation.
"""
import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

_MODEL_NAME = "gemini-flash-latest"
_model = None


def _get_model():
    global _model
    if _model is not None:
        return _model
    api_key = os.environ.get("GOOGLE_API_KEY", "")
    if not api_key:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        _model = genai.GenerativeModel(_MODEL_NAME)
        logger.info(f"Gemini client initialised ({_MODEL_NAME})")
        return _model
    except Exception as exc:
        logger.warning(f"Gemini init failed: {exc}")
        return None


def generate(prompt: str) -> Optional[str]:
    """Single-turn text generation. Returns None if Gemini is unavailable."""
    model = _get_model()
    if model is None:
        return None
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as exc:
        logger.warning(f"Gemini generate error: {exc}")
        return None


def chat(system_context: str, history: list[dict], message: str) -> Optional[str]:
    """
    Multi-turn chat. history is a list of {"role": "user"|"assistant", "content": "..."}.
    The system_context is prepended as the first exchange so Gemini has financial data.
    Returns the model reply text, or None on failure.
    """
    model = _get_model()
    if model is None:
        return None
    try:
        import google.generativeai as genai

        # Convert history to Gemini format (role: user | model)
        gemini_history = [
            {
                "role": "user",
                "parts": [system_context],
            },
            {
                "role": "model",
                "parts": ["Understood. I'm ready to answer questions about your finances."],
            },
        ]
        for turn in history:
            gemini_history.append({
                "role": "user" if turn["role"] == "user" else "model",
                "parts": [turn["content"]],
            })

        convo = model.start_chat(history=gemini_history)
        response = convo.send_message(message)
        return response.text.strip()
    except Exception as exc:
        logger.warning(f"Gemini chat error: {exc}")
        return None
