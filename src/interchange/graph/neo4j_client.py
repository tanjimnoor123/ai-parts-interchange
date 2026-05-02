from __future__ import annotations

from typing import Any

from neo4j import GraphDatabase, Driver

from interchange.config import NEO4J_DATABASE, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USER
from interchange.graph.cypher_safety import enforce_read_only


class Neo4jStore:
    def __init__(self, uri: str | None = None, user: str | None = None, password: str | None = None):
        self._uri = uri or NEO4J_URI
        self._user = user or NEO4J_USER
        self._password = password or NEO4J_PASSWORD
        self._driver: Driver | None = None

    @property
    def driver(self) -> Driver:
        if self._driver is None:
            self._driver = GraphDatabase.driver(self._uri, auth=(self._user, self._password))
        return self._driver

    def close(self) -> None:
        if self._driver is not None:
            self._driver.close()
            self._driver = None

    def run_write(self, query: str, params: dict[str, Any] | None = None) -> None:
        params = params or {}
        with self.driver.session(database=NEO4J_DATABASE) as session:
            session.run(query, params)

    def run_read(self, query: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        params = params or {}
        with self.driver.session(database=NEO4J_DATABASE) as session:
            result = session.run(query, params)
            return [dict(r) for r in result]

    def run_read_only_llm(self, query: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        enforce_read_only(query)
        return self.run_read(query, params)
