"""Delta logic: compare two part spec dicts -> difficulty tier 1–4."""

from __future__ import annotations

import re

from interchange.schemas import TierResult

_TIER_LABELS = {
    1: "Tier 1: Plug and play (no modification required)",
    2: "Tier 2: Requiring a wiring modification",
    3: "Tier 3: Requiring hardware/parts modification (adapters, spacers, harnesses)",
    4: "Tier 4: Requiring structural modification (cutting, welding)",
}


def _norm(s: str | None) -> str:
    return (s or "").lower().strip()


def _nums_equal(a: object, b: object) -> bool:
    if a is None or b is None:
        return False
    try:
        return int(a) == int(b)
    except (TypeError, ValueError):
        return str(a).strip() == str(b).strip()


def tier_for_pair(base: dict, alt: dict) -> TierResult:
    """
    Heuristic tier from structured fields + spec_blob keywords.
    base / alt are Neo4j-style dicts for Part nodes.
    """
    reasons: list[str] = []
    sb = _norm(base.get("spec_blob"))
    sa = _norm(alt.get("spec_blob"))
    combined = sb + " " + sa

    if _structural_kw(combined):
        return TierResult(
            tier=4,
            label=_TIER_LABELS[4],
            rationale="Manual or catalog language suggests structural changes (cut/weld/bracket fab).",
            spec_delta_summary="Structural modification keywords detected.",
        )

    pins_b = base.get("connector_pins")
    pins_a = alt.get("connector_pins")
    conn_b = _norm(base.get("connector_type"))
    conn_a = _norm(alt.get("connector_type"))
    bolt_b = _norm(base.get("bolt_pattern"))
    bolt_a = _norm(alt.get("bolt_pattern"))
    thread_b = _norm(base.get("thread_pitch"))
    thread_a = _norm(alt.get("thread_pitch"))

    if pins_b is not None and pins_a is not None and not _nums_equal(pins_b, pins_a):
        reasons.append("connector pin count differs")
    if conn_b and conn_a and conn_b != conn_a:
        reasons.append("connector type differs")
    if bolt_b and bolt_a and bolt_b != bolt_a:
        reasons.append("mounting / bolt pattern differs")
    if thread_b and thread_a and thread_b != thread_a:
        reasons.append("sensor thread or pitch differs")

    # Same connector family and mounting -> Tier 1
    if not reasons:
        return TierResult(
            tier=1,
            label=_TIER_LABELS[1],
            rationale="Key electrical and mechanical interfaces match in structured fields.",
            spec_delta_summary="No material deltas in connector, bolt pattern, or thread fields.",
        )

    # Wiring-first deltas
    if any(r.startswith("connector") for r in reasons) and not any(
        x in reasons for x in ("mounting / bolt pattern differs",)
    ):
        return TierResult(
            tier=2,
            label=_TIER_LABELS[2],
            rationale="; ".join(reasons),
            spec_delta_summary="; ".join(reasons),
        )

    # Hardware / bracket / spacer style
    if "mounting / bolt pattern differs" in reasons or "sensor thread or pitch differs" in reasons:
        return TierResult(
            tier=3,
            label=_TIER_LABELS[3],
            rationale="; ".join(reasons),
            spec_delta_summary="; ".join(reasons),
        )

    return TierResult(
        tier=2,
        label=_TIER_LABELS[2],
        rationale="; ".join(reasons),
        spec_delta_summary="; ".join(reasons),
    )


def _structural_kw(text: str) -> bool:
    return bool(re.search(r"\b(weld|welding|cut|cutting|fabricat|structural|grind)\b", text))
