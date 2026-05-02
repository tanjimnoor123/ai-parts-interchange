"""LLM-assisted install guidance grounded in graph facts + retrieved manual snippets."""

from __future__ import annotations

import json

from interchange.config import GEMINI_CHAT_MODEL, GOOGLE_API_KEY


_GUIDE_PROMPT = """You are helping a DIYer understand what installing an alternate automotive part may involve.

You MUST:
- Ground your answer ONLY in the provided graph JSON and manual excerpts JSON.
- If the manuals do not contain relevant install details, say what is missing and what a professional should verify.
- Do NOT invent exact torque values, part numbers, or wiring pinouts unless they appear in the excerpts.
- Be explicit about uncertainty.

Return ONLY JSON with this schema:
{{
  "summary_bullets": string[],
  "likely_steps": string[],
  "tools_you_may_need": string[],
  "safety_notes": string[],
  "when_to_stop_and_use_a_shop": string[]
}}

Graph JSON:
{graph_json}

Manual excerpts JSON:
{manual_json}

Tiering draft (may be imperfect):
{draft}
"""


def generate_install_guidance(
    graph_rows: list[dict],
    manual_hits: list[dict],
    draft: str,
) -> dict:
    if not GOOGLE_API_KEY:
        return {
            "skipped": True,
            "reason": "GOOGLE_API_KEY not set",
        }
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            model=GEMINI_CHAT_MODEL,
            google_api_key=GOOGLE_API_KEY,
            temperature=0,
        )
        msg = llm.invoke(
            _GUIDE_PROMPT.format(
                graph_json=json.dumps(graph_rows, default=str)[:12000],
                manual_json=json.dumps(manual_hits, default=str)[:12000],
                draft=draft[:8000],
            )
        )
        raw = (msg.content or "").strip()
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start == -1 or end <= start:
            return {"parse_error": True, "raw": raw[:2000]}
        return json.loads(raw[start:end])
    except Exception as exc:
        return {"error": str(exc)}
