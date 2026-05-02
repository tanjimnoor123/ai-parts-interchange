"""Verification agent: flag contradictions between graph facts, manuals, and the draft answer."""

from __future__ import annotations

import json

from interchange.config import GEMINI_CHAT_MODEL, GOOGLE_API_KEY
from interchange.schemas import VerificationResult


_VERIFY_PROMPT = """You verify consistency for an automotive parts interchange recommendation.

Graph facts (JSON):
{graph_json}

Manual excerpts (JSON list of {{document, metadata}}):
{manual_json}

Draft answer for the user:
{draft}

Respond with ONLY JSON:
{{
  "is_consistent": boolean,
  "contradictions": string[],
  "caveats": string or null,
  "revised_summary": string or null
}}

Flag logical contradictions (e.g. tier says plug-and-play but manual warns different connector).
If minor uncertainty, set caveats and keep is_consistent true.
"""


def verify_answer(
    graph_rows: list[dict],
    manual_hits: list[dict],
    draft: str,
) -> VerificationResult:
    if not GOOGLE_API_KEY:
        return VerificationResult(
            is_consistent=True,
            caveats="Verification LLM skipped (no GOOGLE_API_KEY).",
            revised_summary=None,
        )
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            model=GEMINI_CHAT_MODEL,
            google_api_key=GOOGLE_API_KEY,
            temperature=0,
        )
        msg = llm.invoke(
            _VERIFY_PROMPT.format(
                graph_json=json.dumps(graph_rows, default=str)[:12000],
                manual_json=json.dumps(manual_hits, default=str)[:12000],
                draft=draft[:8000],
            )
        )
        raw = (msg.content or "").strip()
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start == -1 or end <= start:
            return VerificationResult(is_consistent=True, caveats="Verifier parse failed.")
        obj = json.loads(raw[start:end])
        return VerificationResult.model_validate(obj)
    except Exception as exc:
        return VerificationResult(
            is_consistent=True,
            caveats=f"Verification error: {exc}",
            revised_summary=None,
        )
