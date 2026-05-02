from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

RecordType = Literal["part", "fitment", "interchange"]


class PartRecord(BaseModel):
    """Normalized part row (ingestion / graph)."""

    record_type: Literal["part"] = "part"
    part_id: str = Field(..., description="Stable id, e.g. TOY-ALT-001")
    part_number: str
    name: str
    brand: str
    category: str
    voltage: str | None = None
    amperage: str | None = None
    connector_type: str | None = None
    connector_pins: int | None = None
    bolt_pattern: str | None = None
    thread_pitch: str | None = None
    weight_lbs: float | None = None
    notes: str | None = None
    spec_blob: str | None = Field(
        default=None,
        description="Free-text technical summary for delta / LLM comparison",
    )


class FitmentRecord(BaseModel):
    """Part applies to a specific vehicle."""

    record_type: Literal["fitment"] = "fitment"
    part_id: str
    year: int
    make: str
    model: str
    trim: str | None = None


class InterchangeRecord(BaseModel):
    """Optional cross-reference between two part ids (same or cross-brand)."""

    record_type: Literal["interchange"] = "interchange"
    part_id_a: str
    part_id_b: str
    confidence: float = Field(ge=0.0, le=1.0, default=0.9)
    source: str | None = "synthetic_sample"


class ManualStructuredExtract(BaseModel):
    """LLM structured output from a manual chunk (JSON schema target)."""

    warnings: list[str] = Field(default_factory=list)
    torque_specs_nm: list[str] = Field(default_factory=list)
    connector_type: str | None = None
    bolt_pattern: str | None = None
    pin_count: int | None = None
    installation_notes: str | None = None
    requires_modification: bool | None = None
    modification_kind: str | None = None


class TierResult(BaseModel):
    tier: int = Field(ge=1, le=4)
    label: str
    rationale: str
    spec_delta_summary: str | None = None


class VerificationResult(BaseModel):
    is_consistent: bool
    contradictions: list[str] = Field(default_factory=list)
    caveats: str | None = None
    revised_summary: str | None = None


def parse_jsonl_line(obj: dict[str, Any]) -> PartRecord | FitmentRecord | InterchangeRecord:
    rt = obj.get("record_type", "part")
    if rt == "part":
        return PartRecord.model_validate(obj)
    if rt == "fitment":
        return FitmentRecord.model_validate(obj)
    if rt == "interchange":
        return InterchangeRecord.model_validate(obj)
    raise ValueError(f"Unknown record_type: {rt}")
