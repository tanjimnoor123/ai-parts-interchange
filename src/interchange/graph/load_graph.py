from __future__ import annotations

from interchange.graph.neo4j_client import Neo4jStore
from interchange.ingest.sample_data import load_records
from interchange.schemas import FitmentRecord, InterchangeRecord, PartRecord


CONSTRAINTS = """
CREATE CONSTRAINT brand_name IF NOT EXISTS FOR (b:Brand) REQUIRE b.name IS UNIQUE;
CREATE CONSTRAINT category_name IF NOT EXISTS FOR (c:Category) REQUIRE c.name IS UNIQUE;
CREATE CONSTRAINT part_uid IF NOT EXISTS FOR (p:Part) REQUIRE p.part_id IS UNIQUE;
CREATE CONSTRAINT vehicle_uid IF NOT EXISTS FOR (v:Vehicle) REQUIRE v.vehicle_id IS UNIQUE;
"""


def apply_constraints(store: Neo4jStore) -> None:
    for stmt in CONSTRAINTS.strip().split(";"):
        stmt = stmt.strip()
        if stmt:
            store.run_write(stmt)


def load_from_jsonl(store: Neo4jStore, path=None) -> None:
    records = load_records(path)
    parts = [r for r in records if isinstance(r, PartRecord)]
    fits = [r for r in records if isinstance(r, FitmentRecord)]
    inter = [r for r in records if isinstance(r, InterchangeRecord)]

    for p in parts:
        store.run_write(
            """
            MERGE (b:Brand {name: $brand})
            MERGE (c:Category {name: $category})
            MERGE (part:Part {part_id: $part_id})
            SET part.part_number = $part_number,
                part.name = $name,
                part.voltage = $voltage,
                part.amperage = $amperage,
                part.connector_type = $connector_type,
                part.connector_pins = $connector_pins,
                part.bolt_pattern = $bolt_pattern,
                part.thread_pitch = $thread_pitch,
                part.weight_lbs = $weight_lbs,
                part.notes = $notes,
                part.spec_blob = $spec_blob
            MERGE (part)-[:OF_BRAND]->(b)
            MERGE (part)-[:IN_CATEGORY]->(c)
            """,
            {
                "part_id": p.part_id,
                "part_number": p.part_number,
                "name": p.name,
                "brand": p.brand,
                "category": p.category,
                "voltage": p.voltage,
                "amperage": p.amperage,
                "connector_type": p.connector_type,
                "connector_pins": p.connector_pins,
                "bolt_pattern": p.bolt_pattern,
                "thread_pitch": p.thread_pitch,
                "weight_lbs": p.weight_lbs,
                "notes": p.notes,
                "spec_blob": p.spec_blob,
            },
        )

    for f in fits:
        trim = f.trim or ""
        vid = f"{f.year}|{f.make}|{f.model}|{trim}"
        store.run_write(
            """
            MATCH (p:Part {part_id: $part_id})
            MERGE (v:Vehicle {vehicle_id: $vehicle_id})
            SET v.year = $year, v.make = $make, v.model = $model, v.trim = $trim
            MERGE (p)-[:FITS]->(v)
            """,
            {
                "part_id": f.part_id,
                "vehicle_id": vid,
                "year": f.year,
                "make": f.make,
                "model": f.model,
                "trim": trim,
            },
        )

    for edge in inter:
        a, b = sorted([edge.part_id_a, edge.part_id_b])
        store.run_write(
            """
            MATCH (x:Part {part_id: $a}), (y:Part {part_id: $b})
            MERGE (x)-[:INTERCHANGEABLE_WITH {confidence: $confidence, source: $source}]->(y)
            """,
            {
                "a": a,
                "b": b,
                "confidence": edge.confidence,
                "source": edge.source or "sample",
            },
        )
