"""Streamlit dashboard: vehicle + part selection, tiers, manual citations, verification."""

from __future__ import annotations

import json
from typing import Any

import streamlit as st

from interchange.config import GOOGLE_API_KEY
from interchange.delta.tiers import tier_for_pair
from interchange.graph.neo4j_client import Neo4jStore
from interchange.manuals.chunk_embed import get_manual_index
from interchange.rag.agent import GraphRAGAgent
from interchange.rag.verification import verify_answer


@st.cache_resource
def get_store() -> Neo4jStore:
    return Neo4jStore()


@st.cache_resource
def get_manuals():
    return get_manual_index()


def _fetch_vehicles(store: Neo4jStore) -> list[dict[str, Any]]:
    q = """
    MATCH (v:Vehicle)
    RETURN v.vehicle_id AS vehicle_id, v.year AS year, v.make AS make,
           v.model AS model, v.trim AS trim
    ORDER BY v.make, v.model, v.year
    """
    return store.run_read(q)


def _fetch_categories(store: Neo4jStore) -> list[str]:
    rows = store.run_read("MATCH (c:Category) RETURN c.name AS name ORDER BY name")
    return [r["name"] for r in rows]


def _fetch_parts(store: Neo4jStore, vehicle_id: str, category: str) -> list[dict[str, Any]]:
    q = """
    MATCH (p:Part)-[:IN_CATEGORY]->(c:Category {name: $category})
    MATCH (p)-[:FITS]->(v:Vehicle {vehicle_id: $vehicle_id})
    RETURN properties(p) AS p
    """
    rows = store.run_read(q, {"vehicle_id": vehicle_id, "category": category})
    out = []
    for r in rows:
        node = r.get("p")
        if isinstance(node, dict):
            out.append(dict(node))
    return out


def _fetch_interchanges(store: Neo4jStore, part_id: str) -> list[dict[str, Any]]:
    q = """
    MATCH (base:Part {part_id: $part_id})-[r:INTERCHANGEABLE_WITH]-(alt:Part)
    RETURN properties(alt) AS alt, r.confidence AS confidence
    """
    rows = store.run_read(q, {"part_id": part_id})
    out = []
    for r in rows:
        alt = r.get("alt")
        if isinstance(alt, dict):
            d = dict(alt)
            d["_confidence"] = r.get("confidence")
            out.append(d)
    return out


def main() -> None:
    st.set_page_config(page_title="AI Parts Interchange", layout="wide")
    st.title("AI-powered automotive component interchange (GraphRAG)")
    st.caption("Toyota · Honda · Acura · Lexus — sample knowledge graph + manual RAG")

    store = get_store()
    manuals = get_manuals()

    try:
        vehicles = _fetch_vehicles(store)
        categories = _fetch_categories(store)
    except Exception as exc:
        st.error(f"Neo4j connection failed: {exc}")
        st.info("Set NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD in `.env` and run `python -m interchange.scripts.load_graph`.")
        return

    if not vehicles:
        st.warning("No vehicles in graph. Run `python -m interchange.scripts.load_graph`.")
        return

    col_a, col_b = st.columns(2)
    with col_a:
        v_labels = [f"{v['year']} {v['make']} {v['model']} ({v['vehicle_id']})" for v in vehicles]
        vi = st.selectbox("Vehicle", range(len(v_labels)), format_func=lambda i: v_labels[i])
        vehicle_id = vehicles[vi]["vehicle_id"]
    with col_b:
        cat = st.selectbox("Part category", categories if categories else ["Alternator"])

    parts = _fetch_parts(store, vehicle_id, cat)
    if not parts:
        st.info("No parts for this vehicle/category in the graph.")
        return

    part_labels = [f"{p.get('part_number')} — {p.get('name')} ({p.get('part_id')})" for p in parts]
    pi = st.selectbox("Your part", range(len(part_labels)), format_func=lambda i: part_labels[i])
    base = parts[pi]

    alts = _fetch_interchanges(store, base["part_id"])

    q_manual = f"{base.get('name')} {base.get('spec_blob') or ''} installation warnings"
    manual_hits = manuals.query(q_manual, k=5)

    st.subheader("Modifiable alternatives")
    if not alts:
        st.write("No interchange edges found for this part in the sample graph.")
    results_payload: list[dict[str, Any]] = []
    draft_lines: list[str] = []

    for alt in alts:
        tr = tier_for_pair(base, alt)
        results_payload.append(
            {
                "alternate_part_id": alt.get("part_id"),
                "alternate_part_number": alt.get("part_number"),
                "confidence": alt.get("_confidence"),
                "tier": tr.tier,
                "tier_label": tr.label,
                "rationale": tr.rationale,
            }
        )
        draft_lines.append(
            f"{alt.get('part_number')}: {tr.label} — {tr.rationale}"
        )

    if results_payload:
        st.dataframe(results_payload, use_container_width=True)

    with st.expander("Manual excerpts (vector retrieval)", expanded=True):
        if not manual_hits:
            st.write("No indexed manuals found. Add PDFs under `data/manuals/` and run `python -m interchange.scripts.index_manuals`.")
        for h in manual_hits:
            meta = h.get("metadata") or {}
            st.markdown(f"**{meta.get('source_file')}** p.{meta.get('page')}")
            st.write(h.get("document", "")[:1200])

    draft = (
        f"Vehicle {vehicle_id}; base part {base.get('part_id')} ({base.get('part_number')}).\n"
        + "\n".join(draft_lines)
    )
    graph_rows = [{"base": base, "alternates": alts}]

    with st.spinner("Running verification agent..."):
        ver = verify_answer(graph_rows, manual_hits, draft)

    st.subheader("Verification")
    st.write(
        "Consistent:"
        f" **{'yes' if ver.is_consistent else 'no'}**"
    )
    if ver.contradictions:
        st.error("Contradictions: " + "; ".join(ver.contradictions))
    if ver.caveats:
        st.warning(ver.caveats)
    if ver.revised_summary:
        st.info(ver.revised_summary)

    export_obj = {
        "vehicle_id": vehicle_id,
        "category": cat,
        "base_part": base,
        "alternates": results_payload,
        "manual_hits": manual_hits,
        "verification": ver.model_dump(),
    }
    st.download_button(
        "Export JSON summary",
        data=json.dumps(export_obj, default=str, indent=2),
        file_name="interchange_export.json",
        mime="application/json",
    )

    st.divider()
    st.subheader("Optional: natural language → Cypher (requires GOOGLE_API_KEY)")
    if not GOOGLE_API_KEY:
        st.caption("Set GOOGLE_API_KEY in `.env` to enable Gemini NL→Cypher.")
    else:
        nl_q = st.text_input("Ask the knowledge graph", value=f"List parts that fit vehicle {vehicle_id} in category {cat}")
        if st.button("Run GraphRAG query"):
            agent = GraphRAGAgent(store=store, manuals=manuals)
            hc = agent.hybrid_context(nl_q, part_hint=base.get("part_id", ""))
            if hc.get("error"):
                st.error(hc["error"])
            st.code(hc.get("cypher") or "", language="cypher")
            st.json({"graph_rows": hc.get("graph_rows"), "manual_hits": hc.get("manual_hits")})


if __name__ == "__main__":
    main()
