# Project scope (locked)

## Brands

Toyota, Honda, Acura, Lexus only.

## Seed part categories

1. **Alternator**
2. **Brake pad (front)**
3. **Oxygen sensor (upstream)**

## Manual sources

Place licensed or course-approved service manuals as PDFs under `data/manuals/`. The ingestion pipeline indexes whatever PDFs you add; citations reference filename and page.

## Stack

| Layer | Choice |
|--------|--------|
| Graph DB | Neo4j (Aura or local); Bolt URI `NEO4J_URI` |
| Vector store | Chroma (persistent under `data/chroma/`) |
| Embeddings | Google Generative AI embeddings if `GOOGLE_API_KEY` is set; otherwise Chroma default (local) |
| LLM | Google Gemini via LangChain if `GOOGLE_API_KEY` is set |
| Orchestration | LangChain-style prompts + Python services |
| UI | Streamlit |

## Assumptions

- Interchange edges in the sample dataset are illustrative; production use requires verified catalog data.
- Tier assignments combine rule-based spec comparison and optional LLM assistance when specs are incomplete.
