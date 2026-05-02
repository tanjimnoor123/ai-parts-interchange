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
from interchange.ui.install_guidance import generate_install_guidance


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
    MATCH (p)-[:OF_BRAND]->(b:Brand)
    RETURN properties(p) AS p, b.name AS brand, c.name AS category
    """
    rows = store.run_read(q, {"vehicle_id": vehicle_id, "category": category})
    out = []
    for r in rows:
        node = r.get("p")
        if isinstance(node, dict):
            d = dict(node)
            d["_brand"] = r.get("brand")
            d["_category"] = r.get("category")
            out.append(d)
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


def _fetch_fitment_for_part(store: Neo4jStore, part_id: str, limit: int = 25) -> list[dict[str, Any]]:
    q = """
    MATCH (p:Part {part_id: $part_id})-[:FITS]->(v:Vehicle)
    RETURN v.vehicle_id AS vehicle_id, v.year AS year, v.make AS make, v.model AS model, v.trim AS trim
    ORDER BY v.make, v.model, v.year
    LIMIT $limit
    """
    return store.run_read(q, {"part_id": part_id, "limit": limit})


def _tier_playbook(tier: int) -> dict[str, list[str]]:
    return {
        1: [
            "Expect a direct swap if graph + manual evidence agree on connectors and mounting.",
            "Still verify battery disconnect, belt routing (alternators), and torque procedures from a real manual.",
        ],
        2: [
            "Plan for harness/connector differences: pinouts, retention clips, and possible repinning.",
            "Have wiring diagrams available; confirm PCM/charging regulation behavior after install.",
        ],
        3: [
            "Expect bracket/spacer/adapter hardware differences; you may need additional OEM hardware kits.",
            "Confirm pulley alignment, belt length, and clearance before final torquing.",
        ],
        4: [
            "Structural changes are high risk; stop unless you have fabrication skills + inspection plan.",
            "This tier should be treated as ‘not recommended for typical DIY’ without professional oversight.",
        ],
    }.get(
        tier,
        [
            "Treat this as uncertain; validate against manufacturer documentation before installing.",
        ],
    )


def _spec_compare_rows(base: dict[str, Any], alt: dict[str, Any]) -> list[dict[str, Any]]:
    keys = [
        ("part_number", "Part number"),
        ("voltage", "Voltage"),
        ("amperage", "Amperage"),
        ("connector_type", "Connector type"),
        ("connector_pins", "Connector pins"),
        ("bolt_pattern", "Bolt / mount pattern"),
        ("thread_pitch", "Thread / pitch"),
        ("notes", "Notes"),
        ("spec_blob", "Spec summary"),
    ]
    rows: list[dict[str, Any]] = []
    for k, label in keys:
        bv = base.get(k)
        av = alt.get(k)
        same = bv == av if (bv is not None and av is not None) else None
        rows.append({"field": label, "base": bv, "alternate": av, "same": same})
    return rows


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

    with st.sidebar:
        st.header("Selections")
        v_labels = [f"{v['year']} {v['make']} {v['model']}" for v in vehicles]
        vi = st.selectbox("Vehicle", range(len(v_labels)), format_func=lambda i: v_labels[i])
        vehicle_id = vehicles[vi]["vehicle_id"]
        st.caption(f"vehicle_id: `{vehicle_id}`")

        cat = st.selectbox("Part category", categories if categories else ["Alternator"])

        parts = _fetch_parts(store, vehicle_id, cat)
        if not parts:
            st.warning("No parts for this vehicle/category in the graph.")
            return

        part_labels = [f"{p.get('part_number')} — {p.get('name')}" for p in parts]
        pi = st.selectbox("Your part", range(len(part_labels)), format_func=lambda i: part_labels[i])
        base = parts[pi]

        st.divider()
        st.caption("This demo combines **Neo4j (hard fitment + interchange)** with **manual RAG (soft warnings)**.")
        st.caption("Not a substitute for manufacturer documentation or professional diagnosis.")

    alts = _fetch_interchanges(store, base["part_id"])

    q_manual = (
        f"{cat} {base.get('name')} {base.get('part_number')} "
        f"{base.get('spec_blob') or ''} installation connector wiring torque warning"
    )
    manual_hits = manuals.query(q_manual, k=8)

    tab_overview, tab_compat, tab_manuals, tab_install, tab_advanced = st.tabs(
        ["Overview", "Compatibility & tiers", "Manual evidence", "Install plan", "Advanced (NL→Cypher)"]
    )

    with tab_overview:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Selected vehicle", f"{vehicles[vi]['year']} {vehicles[vi]['make']} {vehicles[vi]['model']}")
        c2.metric("Category", cat)
        c3.metric("Base brand", str(base.get("_brand") or "—"))
        c4.metric("Interchange candidates", str(len(alts)))

        st.subheader("Your selected part (from Neo4j)")
        st.write(
            {
                "part_id": base.get("part_id"),
                "part_number": base.get("part_number"),
                "name": base.get("name"),
                "brand": base.get("_brand"),
                "category": base.get("_category"),
                "voltage": base.get("voltage"),
                "amperage": base.get("amperage"),
                "connector_type": base.get("connector_type"),
                "connector_pins": base.get("connector_pins"),
                "bolt_pattern": base.get("bolt_pattern"),
                "thread_pitch": base.get("thread_pitch"),
            }
        )

        with st.expander("Vehicles this base part fits (sample graph)", expanded=False):
            fit_rows = _fetch_fitment_for_part(store, base["part_id"], limit=30)
            if not fit_rows:
                st.write("No FITS rows found (unexpected for this dataset).")
            else:
                st.dataframe(fit_rows)

    results_payload: list[dict[str, Any]] = []
    draft_lines: list[str] = []

    with tab_compat:
        st.subheader("Modifiable alternatives (ranked)")
        if not alts:
            st.info("No `INTERCHANGEABLE_WITH` edges found for this part in the sample graph.")
        else:
            for alt in alts:
                tr = tier_for_pair(base, alt)
                results_payload.append(
                    {
                        "alternate_part_id": alt.get("part_id"),
                        "alternate_part_number": alt.get("part_number"),
                        "alternate_name": alt.get("name"),
                        "graph_confidence": alt.get("_confidence"),
                        "swap_tier": tr.tier,
                        "tier_label": tr.label,
                        "tier_rationale": tr.rationale,
                        "alt_voltage": alt.get("voltage"),
                        "alt_amperage": alt.get("amperage"),
                        "alt_connector_type": alt.get("connector_type"),
                        "alt_connector_pins": alt.get("connector_pins"),
                        "alt_bolt_pattern": alt.get("bolt_pattern"),
                        "alt_thread_pitch": alt.get("thread_pitch"),
                    }
                )
                draft_lines.append(f"{alt.get('part_number')}: {tr.label} — {tr.rationale}")

            st.dataframe(results_payload)

            st.subheader("Pick an alternate to inspect")
            alt_labels = [f"{a.get('part_number')} — {a.get('name')} ({a.get('part_id')})" for a in alts]
            ai = st.selectbox("Alternate", range(len(alt_labels)), format_func=lambda i: alt_labels[i])
            alt = alts[ai]
            tr = tier_for_pair(base, alt)

            st.markdown(f"**Tier:** {tr.tier} — {tr.label}")
            for line in _tier_playbook(tr.tier):
                st.write(f"- {line}")

            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Base part**")
                st.json(
                    {
                        "part_id": base.get("part_id"),
                        "part_number": base.get("part_number"),
                        "name": base.get("name"),
                        "brand": base.get("_brand"),
                    }
                )
            with c2:
                st.markdown("**Alternate part**")
                st.json(
                    {
                        "part_id": alt.get("part_id"),
                        "part_number": alt.get("part_number"),
                        "name": alt.get("name"),
                    }
                )

            st.subheader("Spec comparison (graph fields)")
            st.dataframe(_spec_compare_rows(base, alt))

            with st.expander("Cross-vehicle fitment for this alternate (sample graph)", expanded=False):
                st.dataframe(_fetch_fitment_for_part(store, alt["part_id"], limit=30))

    with tab_manuals:
        st.subheader("Manual excerpts (vector retrieval)")
        if not manual_hits:
            st.warning(
                "No indexed manuals found. Add PDFs under `data/manuals/` and run "
                "`python -m interchange.scripts.index_manuals`."
            )
        else:
            st.caption("These snippets are for **warnings/context**, not proof of interchange by themselves.")
            for idx, h in enumerate(manual_hits, start=1):
                meta = h.get("metadata") or {}
                dist = h.get("distance")
                title = f"{idx}. {meta.get('source_file')} — page {meta.get('page')}"
                if dist is not None:
                    title += f" (distance: {dist:.4f})"
                with st.expander(title, expanded=(idx <= 2)):
                    st.write(h.get("document", "")[:2500])

    draft = (
        f"Vehicle {vehicle_id}; category {cat}; base part {base.get('part_id')} ({base.get('part_number')}).\n"
        + "\n".join(draft_lines)
    )
    graph_rows = [{"vehicle": {"vehicle_id": vehicle_id}, "base": base, "alternates": alts}]

    with tab_install:
        st.subheader("Verification (LLM)")
        with st.spinner("Running verification agent..."):
            ver = verify_answer(graph_rows, manual_hits, draft)

        st.write(f"Consistent: **{'yes' if ver.is_consistent else 'no'}**")
        if ver.contradictions:
            st.error("Contradictions: " + "; ".join(ver.contradictions))
        if ver.caveats:
            st.warning(str(ver.caveats))
        if ver.revised_summary:
            st.info(str(ver.revised_summary))

        st.subheader("Install guidance (LLM, grounded)")
        st.caption("Generated from graph JSON + retrieved manual snippets. If manuals are weak, guidance will be conservative.")
        if not GOOGLE_API_KEY:
            st.info("Set `GOOGLE_API_KEY` in `.env` to enable install guidance.")
        else:
            with st.spinner("Generating install guidance..."):
                guide = generate_install_guidance(graph_rows, manual_hits, draft)
            if guide.get("skipped"):
                st.warning("Install guidance skipped (no API key).")
            elif guide.get("error"):
                st.error(str(guide.get("error")))
            elif guide.get("parse_error"):
                st.warning("Could not parse install guidance JSON.")
                st.code(str(guide.get("raw") or ""))
            else:
                for k in ["summary_bullets", "likely_steps", "tools_you_may_need", "safety_notes", "when_to_stop_and_use_a_shop"]:
                    items = guide.get(k) or []
                    if not items:
                        continue
                    st.markdown(f"**{k.replace('_', ' ')}**")
                    for it in items:
                        st.write(f"- {it}")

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

    with tab_advanced:
        st.subheader("Natural language → Cypher + hybrid retrieval")
        if not GOOGLE_API_KEY:
            st.info("Set `GOOGLE_API_KEY` in `.env` to enable Gemini NL→Cypher.")
        else:
            nl_q = st.text_input(
                "Ask the knowledge graph",
                value=f"List parts that fit vehicle {vehicle_id} in category {cat}",
            )
            if st.button("Run GraphRAG query"):
                agent = GraphRAGAgent(store=store, manuals=manuals)
                hc = agent.hybrid_context(nl_q, part_hint=base.get("part_id", ""))
                if hc.get("error"):
                    st.error(hc["error"])
                st.code(hc.get("cypher") or "", language="cypher")
                st.json({"graph_rows": hc.get("graph_rows"), "manual_hits": hc.get("manual_hits")})


if __name__ == "__main__":
    main()
