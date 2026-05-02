# Evaluation notes

## Gold queries

See [eval/gold_queries.json](../eval/gold_queries.json) for ten scripted scenarios covering fitment lookup, interchange edges, brake and oxygen sensor paths, category enumeration, manual retrieval, and verification.

## How to run checks manually

1. Load graph: `python -m interchange.scripts.load_graph`
2. Optional manuals: place PDFs in `data/manuals/` then `python -m interchange.scripts.index_manuals`
3. UI: `python -m interchange.scripts.run_ui` or `streamlit run src/interchange/ui/app.py`

Walk each gold query in the Streamlit UI or run equivalent Cypher in Neo4j Browser.

## Limitations (explicit)

- **Sample data**: Interchange and fitment rows are synthetic illustrations, not certified catalog data.
- **LLM variance**: NL→Cypher and verification depend on Gemini; outputs should be spot-checked.
- **Manual coverage**: Vector answers are only as good as the PDFs you legally index.
- **Safety**: Tier logic uses heuristics; never substitute for professional diagnosis or manufacturer bulletins.

## Suggested screenshots for the report

1. Dashboard with vehicle, category, and tier table populated.
2. Manual excerpts panel showing source filename + page.
3. Verification panel showing consistency flag and optional contradictions.
4. Optional: exported JSON download preview.
