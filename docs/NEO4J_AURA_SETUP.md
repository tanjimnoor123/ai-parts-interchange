# Neo4j Aura: create an instance for this project

Do this **once** in the browser. Your database stays on Neo4j’s servers; your repo only holds code and `.env` on your laptop.

## 1. Create the instance

1. Sign in at [Neo4j Aura Console](https://console.neo4j.io/).
2. Choose **Create instance** (AuraDB).
3. Pick **Free** if it meets your course needs.
4. Choose a **region** close to you.
5. Set an **instance name** (e.g. `ai-parts-interchange`).
6. Note the **database password** Neo4j generates (or set one you save securely). You cannot recover it later without resetting.

Wait until the instance status is **Running** (can take a minute).

## 2. Collect connection details

Open your instance → **Connect** or **Connection URI**:

| Field | Where to find it | Typical value |
|--------|------------------|----------------|
| Bolt URI | Aura “URI” / Connection | `neo4j+s://xxxxxxxx.databases.neo4j.io` |
| Username | Connection details | Often `neo4j` |
| Password | The password you saved | (secret) |
| Database name | Aura database dropdown / docs | Often `neo4j`; use exactly what Aura lists as the **default** database |

Use **`neo4j+s://`** (TLS) for Aura, matching what Neo4j shows.

## 3. Copy into local `.env` only

In the project root, copy [`.env.example`](../.env.example) to `.env` if needed, then set:

- `NEO4J_URI`
- `NEO4J_USERNAME`
- `NEO4J_PASSWORD`
- `NEO4J_DATABASE`

Never commit `.env` or paste passwords into GitHub.

## 4. Verify from Terminal

```bash
cd ai-parts-interchange
source venv/bin/activate   # or: source .venv/bin/activate
pip install -r requirements.txt && pip install -e .
python -m interchange.scripts.verify_env
python -m interchange.scripts.load_graph
```

Open **Neo4j Browser** from Aura (or your driver) and confirm nodes such as `Part`, `Vehicle`, `Brand` exist after `load_graph`.

### Queries to confirm the load

Run in Neo4j Browser:

```cypher
MATCH (p:Part) RETURN count(p) AS parts;
MATCH (v:Vehicle) RETURN count(v) AS vehicles;
MATCH (b:Brand) RETURN b.name ORDER BY b.name;
MATCH (p:Part)-[:FITS]->(v:Vehicle)
RETURN p.part_id, v.vehicle_id LIMIT 10;
```

You should see non-zero counts for parts and vehicles after a successful `load_graph`.

### If `verify_env` or `load_graph` fails with “Cannot resolve address”

- Confirm the Aura instance is **Running** (not paused or deleted).
- Recopy **NEO4J_URI** from Aura (must match `neo4j+s://….databases.neo4j.io`).
- Retry from your own network (some VPNs or DNS filters block `*.databases.neo4j.io`).

## 5. Optional: Neo4j Desktop instead of Aura

If you prefer a **local** database, use Neo4j Desktop, create a local DB, and set `NEO4J_URI` to something like `bolt://localhost:7687` (scheme may differ from Aura). You do **not** need an Aura instance in that workflow.
