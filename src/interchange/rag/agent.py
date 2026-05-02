"""LangChain-style NL → read-only Cypher + hybrid manual retrieval."""

from __future__ import annotations

import json
from typing import Any

from interchange.config import GEMINI_CHAT_MODEL, GOOGLE_API_KEY
from interchange.graph.cypher_safety import enforce_read_only
from interchange.graph.neo4j_client import Neo4jStore
from interchange.graph.schema_prompt import GRAPH_SCHEMA_FOR_LLM
from interchange.manuals.chunk_embed import ManualIndex, NullManualIndex, get_manual_index


_CYPHER_PROMPT = """You are a Neo4j expert. Generate a single read-only Cypher query.

{schema}

User question:
{question}

Rules:
- Answer with ONLY the Cypher query, no markdown fences, no commentary.
- Use parameters with $param only if needed; otherwise literal filters are fine.
- Prefer returning distinct Part nodes or rows with part_id, part_number, name.
"""


class GraphRAGAgent:
    def __init__(
        self,
        store: Neo4jStore | None = None,
        manuals: ManualIndex | NullManualIndex | None = None,
    ):
        self.store = store or Neo4jStore()
        self.manuals = manuals or get_manual_index()

    def nl_to_cypher(self, question: str) -> str:
        if not GOOGLE_API_KEY:
            raise RuntimeError("GOOGLE_API_KEY is required for NL→Cypher.")
        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            model=GEMINI_CHAT_MODEL,
            google_api_key=GOOGLE_API_KEY,
            temperature=0,
        )
        prompt = _CYPHER_PROMPT.format(schema=GRAPH_SCHEMA_FOR_LLM, question=question.strip())
        msg = llm.invoke(prompt)
        text = (msg.content or "").strip()
        text = text.removeprefix("```cypher").removeprefix("```").removesuffix("```").strip()
        enforce_read_only(text)
        return text

    def run_cypher(self, cypher: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        return self.store.run_read_only_llm(cypher, params)

    def hybrid_context(
        self,
        user_question: str,
        part_hint: str | None = None,
        k: int = 5,
    ) -> dict[str, Any]:
        err: str | None = None
        cy = ""
        graph_rows: list[dict[str, Any]] = []
        try:
            cy = self.nl_to_cypher(user_question)
            graph_rows = self.run_cypher(cy)
        except Exception as exc:
            err = str(exc)
        q = user_question if not part_hint else f"{user_question} {part_hint}"
        manual_hits = self.manuals.query(q, k=k)
        return {
            "cypher": cy,
            "graph_rows": graph_rows,
            "manual_hits": manual_hits,
            "error": err,
        }

    def hybrid_context_json(self, user_question: str, part_hint: str | None = None) -> str:
        return json.dumps(self.hybrid_context(user_question, part_hint=part_hint), default=str, indent=2)
