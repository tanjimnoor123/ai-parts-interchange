"""Synthetic normalized records for Toyota / Honda / Acura / Lexus seed categories."""

from __future__ import annotations

import json
from pathlib import Path

from interchange.config import PARTS_JSONL
from interchange.schemas import FitmentRecord, InterchangeRecord, PartRecord

SAMPLE_RECORDS: list[PartRecord | FitmentRecord | InterchangeRecord] = [
    PartRecord(
        part_id="TOY-ALT-1042103510",
        part_number="104210-3510",
        name="Alternator 12V 130A",
        brand="Toyota",
        category="Alternator",
        voltage="12",
        amperage="130",
        connector_type="oval 4-pin",
        connector_pins=4,
        bolt_pattern="3-bolt triangular",
        notes="Denso-style mounting",
        spec_blob="12V, 130A, 4-pin oval regulator connector, 3-bolt triangular pivot/L bracket",
    ),
    PartRecord(
        part_id="LEX-ALT-1042103511",
        part_number="104210-3511",
        name="Alternator 12V 130A",
        brand="Lexus",
        category="Alternator",
        voltage="12",
        amperage="130",
        connector_type="oval 4-pin",
        connector_pins=4,
        bolt_pattern="3-bolt triangular",
        notes="Same Denso family as Toyota",
        spec_blob="12V, 130A, 4-pin oval, 3-bolt triangular — interchangeable with Toyota sibling PN",
    ),
    PartRecord(
        part_id="HON-ALT-31100RNAA01",
        part_number="31100-RNA-A01",
        name="Alternator 12V 120A",
        brand="Honda",
        category="Alternator",
        voltage="12",
        amperage="120",
        connector_type="rectangular 4-pin",
        connector_pins=4,
        bolt_pattern="3-bolt inline",
        notes="Honda Civic / Accord family",
        spec_blob="12V, 120A, rectangular 4-pin plug, 3-bolt inline mount",
    ),
    PartRecord(
        part_id="ACU-ALT-31100RYEA01",
        part_number="31100-RYE-A01",
        name="Alternator 12V 120A",
        brand="Acura",
        category="Alternator",
        voltage="12",
        amperage="120",
        connector_type="rectangular 4-pin",
        connector_pins=4,
        bolt_pattern="3-bolt inline",
        notes="TSX / ILX era — Honda PN interchange",
        spec_blob="12V, 120A, rectangular 4-pin — shared with Honda rotation",
    ),
    PartRecord(
        part_id="TOY-BRK-0446506070",
        part_number="04465-06070",
        name="Front brake pad set ceramic",
        brand="Toyota",
        category="Brake pad (front)",
        bolt_pattern="slide pin kit M14",
        notes="Camry / Avalon platform",
        spec_blob="Ceramic, hardware kit includes slide pins; pin bracket spacing std Toyota",
    ),
    PartRecord(
        part_id="LEX-BRK-0446506071",
        part_number="04465-06071",
        name="Front brake pad set ceramic",
        brand="Lexus",
        category="Brake pad (front)",
        bolt_pattern="slide pin kit M14",
        notes="ES350 variant — same backing plate as Toyota Camry",
        spec_blob="Ceramic; ES350 front — dimensionally matches Toyota Camry pads",
    ),
    PartRecord(
        part_id="HON-BRK-45022TLAA01",
        part_number="45022-TLA-A01",
        name="Front brake pad set",
        brand="Honda",
        category="Brake pad (front)",
        bolt_pattern="single piston bracket",
        notes="CR-V / Civic FC",
        spec_blob="Hardware differs from Toyota; requires Honda-specific shims",
    ),
    PartRecord(
        part_id="ACU-BRK-45022TZ6A01",
        part_number="45022-TZ6-A01",
        name="Front brake pad set",
        brand="Acura",
        category="Brake pad (front)",
        bolt_pattern="single piston bracket",
        notes="RDX — Honda brake family",
        spec_blob="Shared compound family with Honda CR-V; pad ears match Honda bracket",
    ),
    PartRecord(
        part_id="TOY-O2-8946733140",
        part_number="89467-33140",
        name="Oxygen sensor upstream",
        brand="Toyota",
        category="Oxygen sensor (upstream)",
        connector_type="OBD oval",
        connector_pins=4,
        thread_pitch="M18 x 1.5",
        notes="Wideband upstream",
        spec_blob="M18x1.5; 4-wire oval connector upstream sensor",
    ),
    PartRecord(
        part_id="HON-O2-36531RNA003",
        part_number="36531-RNA-A03",
        name="Oxygen sensor upstream",
        brand="Honda",
        category="Oxygen sensor (upstream)",
        connector_type="flat 4-pin",
        connector_pins=4,
        thread_pitch="M18 x 1.5",
        notes="Different harness connector vs Toyota",
        spec_blob="M18x1.5 sensor body but Honda-specific connector — wiring adaptation common",
    ),
    FitmentRecord(part_id="TOY-ALT-1042103510", year=2019, make="Toyota", model="Camry", trim="LE"),
    FitmentRecord(part_id="TOY-ALT-1042103510", year=2020, make="Toyota", model="Camry", trim="SE"),
    FitmentRecord(part_id="LEX-ALT-1042103511", year=2019, make="Lexus", model="ES350", trim="Base"),
    FitmentRecord(part_id="HON-ALT-31100RNAA01", year=2018, make="Honda", model="Accord", trim="Sport"),
    FitmentRecord(part_id="ACU-ALT-31100RYEA01", year=2017, make="Acura", model="TLX", trim="Base"),
    FitmentRecord(part_id="TOY-BRK-0446506070", year=2019, make="Toyota", model="Camry", trim=None),
    FitmentRecord(part_id="LEX-BRK-0446506071", year=2019, make="Lexus", model="ES350", trim=None),
    FitmentRecord(part_id="HON-BRK-45022TLAA01", year=2019, make="Honda", model="CR-V", trim="EX"),
    FitmentRecord(part_id="ACU-BRK-45022TZ6A01", year=2020, make="Acura", model="RDX", trim="SH-AWD"),
    FitmentRecord(part_id="TOY-O2-8946733140", year=2018, make="Toyota", model="RAV4", trim=None),
    FitmentRecord(part_id="HON-O2-36531RNA003", year=2017, make="Honda", model="Civic", trim="EX-T"),
    InterchangeRecord(part_id_a="TOY-ALT-1042103510", part_id_b="LEX-ALT-1042103511", confidence=0.95),
    InterchangeRecord(part_id_a="HON-ALT-31100RNAA01", part_id_b="ACU-ALT-31100RYEA01", confidence=0.85),
    InterchangeRecord(part_id_a="TOY-BRK-0446506070", part_id_b="LEX-BRK-0446506071", confidence=0.88),
    InterchangeRecord(part_id_a="HON-BRK-45022TLAA01", part_id_b="ACU-BRK-45022TZ6A01", confidence=0.82),
]


def emit_sample_jsonl(path: Path | None = None) -> Path:
    """Write SAMPLE_RECORDS to JSONL for ingestion."""
    out = path or PARTS_JSONL
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for rec in SAMPLE_RECORDS:
            f.write(rec.model_dump_json() + "\n")
    return out


def load_records(path: Path | None = None) -> list[PartRecord | FitmentRecord | InterchangeRecord]:
    p = path or PARTS_JSONL
    if not p.exists():
        emit_sample_jsonl(p)
    out: list[PartRecord | FitmentRecord | InterchangeRecord] = []
    with p.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            rt = obj.get("record_type")
            if rt == "part":
                out.append(PartRecord.model_validate(obj))
            elif rt == "fitment":
                out.append(FitmentRecord.model_validate(obj))
            elif rt == "interchange":
                out.append(InterchangeRecord.model_validate(obj))
            else:
                raise ValueError(rt)
    return out
