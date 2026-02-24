"""Postgres backend for FundBench."""

from __future__ import annotations

import os
from typing import Any

import psycopg2
import psycopg2.extras

from fundbench.data.backends.base import ConfigurationError, FilterClause
from fundbench.data.schema import (
    get_view_columns,
    validate_columns,
    validate_view_name,
)


_OP_MAP = {
    "eq": "=",
    "gte": ">=",
    "lte": "<=",
    "like": "LIKE",
}


class PostgresBackend:
    """Postgres backend using ``DATABASE_URL``."""

    def __init__(self, database_url: str | None = None) -> None:
        self._url = database_url or os.environ.get("DATABASE_URL")
        if not self._url:
            raise ConfigurationError(
                "Postgres backend requires DATABASE_URL environment variable"
            )
        self._conn = psycopg2.connect(self._url)

    # -- DataBackend protocol --------------------------------------------------

    def query(
        self,
        view: str,
        *,
        filters: list[FilterClause] | None = None,
        columns: list[str] | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        validate_view_name(view)
        if columns:
            validate_columns(view, columns)
            col_clause = ", ".join(columns)
        else:
            col_clause = "*"

        sql = f"SELECT {col_clause} FROM {view}"  # noqa: S608
        params: list[Any] = []

        if filters:
            where_parts: list[str] = []
            for f in filters:
                where_parts.append(self._filter_to_sql(f, params))
            sql += " WHERE " + " AND ".join(where_parts)

        if limit is not None:
            sql += f" LIMIT {int(limit)}"

        with self._conn.cursor() as cur:
            # Postgres uses %s for parameters
            pg_sql = sql.replace("?", "%s")
            cur.execute(pg_sql, params)
            col_names = [desc[0] for desc in cur.description]
            return [dict(zip(col_names, row)) for row in cur.fetchall()]

    def get_connection(self) -> Any:
        return self._conn

    def close(self) -> None:
        self._conn.close()

    # -- Helpers ---------------------------------------------------------------

    @staticmethod
    def _filter_to_sql(clause: FilterClause, params: list[Any]) -> str:
        if clause.op == "in":
            if not isinstance(clause.value, (list, tuple)):
                raise ValueError("'in' filter requires a list value")
            placeholders = ", ".join(["?"] * len(clause.value))
            params.extend(clause.value)
            return f"{clause.column} IN ({placeholders})"
        sql_op = _OP_MAP.get(clause.op)
        if sql_op is None:
            raise ValueError(f"Unsupported operator: {clause.op}")
        params.append(clause.value)
        return f"{clause.column} {sql_op} ?"
