"""DuckDB local-file backend for FundBench."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import duckdb

from fundbench.data.backends.base import FilterClause
from fundbench.data.schema import (
    ViewNotFoundError,
    get_view_columns,
    validate_columns,
    validate_view_name,
)


_DEFAULT_DB_PATH = Path("data/fundbench.duckdb")


class DuckDBBackend:
    """DuckDB local-file backend implementing the DataBackend protocol."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        if db_path is None:
            db_path = os.environ.get("FUNDBENCH_DUCKDB_PATH", str(_DEFAULT_DB_PATH))
        self._path = Path(db_path)
        self._conn: duckdb.DuckDBPyConnection = duckdb.connect(str(self._path))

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
                where_parts.append(_filter_to_sql(f, params))
            sql += " WHERE " + " AND ".join(where_parts)

        if limit is not None:
            sql += f" LIMIT {int(limit)}"

        result = self._conn.execute(sql, params)
        col_names = [desc[0] for desc in result.description]
        return [dict(zip(col_names, row)) for row in result.fetchall()]

    def get_connection(self) -> duckdb.DuckDBPyConnection:
        return self._conn

    def close(self) -> None:
        self._conn.close()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_OP_MAP = {
    "eq": "=",
    "gte": ">=",
    "lte": "<=",
    "like": "LIKE",
}


def _filter_to_sql(clause: FilterClause, params: list[Any]) -> str:
    """Translate a FilterClause to a SQL WHERE fragment with positional params."""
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
