"""Load Neo4j constraints + sample JSONL."""

from __future__ import annotations

from interchange.graph.load_graph import apply_constraints, load_from_jsonl
from interchange.graph.neo4j_client import Neo4jStore
from interchange.ingest.sample_data import emit_sample_jsonl


def main() -> None:
    emit_sample_jsonl()
    store = Neo4jStore()
    try:
        apply_constraints(store)
        load_from_jsonl(store)
    finally:
        store.close()
    print("Neo4j load complete.")


if __name__ == "__main__":
    main()
