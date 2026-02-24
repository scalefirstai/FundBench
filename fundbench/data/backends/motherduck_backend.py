"""MotherDuck cloud backend for FundBench."""

from __future__ import annotations

import os
from typing import Any

import duckdb

from fundbench.data.backends.base import ConfigurationError, FilterClause
from fundbench.data.backends.duckdb_backend import _filter_to_sql
from fundbench.data.schema import (
    get_view_columns,
    validate_columns,
    validate_view_name,
)


class MotherDuckBackend:
    """MotherDuck cloud backend using ``MOTHERDUCK_TOKEN``."""

    def __init__(self, token: str | None = None, database: str = "fundbench") -> None:
        self._token = token or os.environ.get("MOTHERDUCK_TOKEN")
        if not self._token:
            raise ConfigurationError(
                "MotherDuck backend requires MOTHERDUCK_TOKEN environment variable"
            )
        self._database = database
        self._conn: duckdb.DuckDBPyConnection = duckdb.connect(
            f"md:{self._database}?motherduck_token={self._token}"
        )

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
