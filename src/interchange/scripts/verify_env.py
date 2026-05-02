"""Check that required Neo4j env vars are set and Bolt connectivity works (no secrets printed)."""

from __future__ import annotations

import sys

from interchange.config import NEO4J_DATABASE, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USER


def _missing(name: str, value: str | None) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def main() -> None:
    problems: list[str] = []
    if _missing("NEO4J_URI", NEO4J_URI):
        problems.append("NEO4J_URI is empty")
    if _missing("NEO4J_USERNAME", NEO4J_USER):
        problems.append("NEO4J_USERNAME is empty")
    if _missing("NEO4J_PASSWORD", NEO4J_PASSWORD):
        problems.append("NEO4J_PASSWORD is empty")
    if _missing("NEO4J_DATABASE", NEO4J_DATABASE):
        problems.append("NEO4J_DATABASE is empty")

    if problems:
        print("Environment check failed:")
        for p in problems:
            print(f"  - {p}")
        print("\nCopy .env.example to .env and fill Neo4j Aura values. See docs/NEO4J_AURA_SETUP.md")
        sys.exit(1)

    print("Environment variables present for Neo4j.")
    print(f"  NEO4J_URI: set ({len(NEO4J_URI)} chars)")
    print(f"  NEO4J_USERNAME: {NEO4J_USER}")
    print(f"  NEO4J_DATABASE: {NEO4J_DATABASE}")

    try:
        from neo4j import GraphDatabase

        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        try:
            driver.verify_connectivity()
        finally:
            driver.close()
    except Exception as exc:
        print(f"\nBolt connectivity failed: {exc}")
        print("Check URI, username, password, and that the Aura instance is Running.")
        sys.exit(2)

    print("Bolt connectivity OK.")
    sys.exit(0)


if __name__ == "__main__":
    main()
