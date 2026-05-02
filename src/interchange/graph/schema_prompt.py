"""Neo4j schema description for LLM text-to-Cypher."""

GRAPH_SCHEMA_FOR_LLM = """
Node labels and properties:
- (:Brand {name: string})  // Toyota, Honda, Acura, Lexus
- (:Category {name: string})  // Alternator, Brake pad (front), Oxygen sensor (upstream)
- (:Part {
    part_id: string,   // unique key e.g. TOY-ALT-1042103510
    part_number: string,
    name: string,
    voltage: string | null,
    amperage: string | null,
    connector_type: string | null,
    connector_pins: int | null,
    bolt_pattern: string | null,
    thread_pitch: string | null,
    weight_lbs: float | null,
    notes: string | null,
    spec_blob: string | null
  })
- (:Vehicle {
    vehicle_id: string,  // format YEAR|MAKE|MODEL|TRIM
    year: int,
    make: string,
    model: string,
    trim: string  // may be empty string
  })

Relationships:
- (:Part)-[:OF_BRAND]->(:Brand)
- (:Part)-[:IN_CATEGORY]->(:Category)
- (:Part)-[:FITS]->(:Vehicle)
- (:Part)-[:INTERCHANGEABLE_WITH {confidence: float, source: string}]->(:Part)
  // Stored in lexicographic order (lower part_id as tail). Query using undirected pattern:
  // MATCH (a:Part)-[:INTERCHANGEABLE_WITH]-(b:Part)

Read-only Cypher rules:
- Only MATCH / OPTIONAL MATCH / WITH / RETURN / ORDER BY / LIMIT / WHERE / UNWIND.
- No writes, no DELETE, no CREATE, no MERGE, no APOC mutations.
"""
