"""LLM: manual chunk -> structured JSON (ManualStructuredExtract)."""

from __future__ import annotations

import json

from interchange.config import GEMINI_CHAT_MODEL, GOOGLE_API_KEY
from interchange.schemas import ManualStructuredExtract


_EXTRACT_PROMPT = """You extract structured installation facts from an automotive service manual excerpt.
Return ONLY valid JSON with keys:
warnings (array of strings),
torque_specs_nm (array of strings),
connector_type (string or null),
bolt_pattern (string or null),
pin_count (integer or null),
installation_notes (string or null),
requires_modification (boolean or null),
modification_kind (string or null).

Excerpt:
---
{text}
---
"""


def extract_structured_from_chunk(text: str) -> ManualStructuredExtract:
    if not GOOGLE_API_KEY or not text.strip():
        return ManualStructuredExtract()
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            model=GEMINI_CHAT_MODEL,
            google_api_key=GOOGLE_API_KEY,
            temperature=0,
        )
        msg = llm.invoke(_EXTRACT_PROMPT.format(text=text[:8000]))
        raw = msg.content if hasattr(msg, "content") else str(msg)
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start == -1 or end <= start:
            return ManualStructuredExtract()
        obj = json.loads(raw[start:end])
        return ManualStructuredExtract.model_validate(obj)
    except Exception:
        return ManualStructuredExtract()
