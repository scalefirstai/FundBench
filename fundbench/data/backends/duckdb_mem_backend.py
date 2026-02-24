"""DuckDB in-memory backend for FundBench — loads Parquet subsets per task."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import duckdb

from fundbench.data.backends.base import FilterClause
from fundbench.data.backends.duckdb_backend import _filter_to_sql
from fundbench.data.schema import (
    VIEW_DEFINITIONS,
    get_view_columns,
    validate_columns,
    validate_view_name,
)


_DEFAULT_DATA_DIR = Path("data")


class DuckDBMemBackend:
    """DuckDB in-memory backend that reads from Parquet files on demand."""

    def __init__(self, data_dir: str | Path | None = None) -> None:
        if data_dir is None:
            data_dir = os.environ.get("FUNDBENCH_DATA_DIR", str(_DEFAULT_DATA_DIR))
        self._data_dir = Path(data_dir)
        self._conn: duckdb.DuckDBPyConnection = duckdb.connect(":memory:")
        self._loaded_views: set[str] = set()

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
        self._ensure_view_loaded(view)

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

    # -- Internals -------------------------------------------------------------

    def _ensure_view_loaded(self, view: str) -> None:
        """Load Parquet files for *view* into an in-memory table if not already loaded."""
        if view in self._loaded_views:
            return

        parquet_glob = self._find_parquet(view)
        if parquet_glob is None:
            # Fall back: create empty table with correct schema
            cols = VIEW_DEFINITIONS[view].columns
            col_defs = ", ".join(
                f"{c.name} VARCHAR" for c in cols
            )
            self._conn.execute(f"CREATE TABLE {view} ({col_defs})")
        else:
            self._conn.execute(
                f"CREATE TABLE {view} AS SELECT * FROM read_parquet('{parquet_glob}')"
            )
        self._loaded_views.add(view)

    def _find_parquet(self, view: str) -> str | None:
        """Find a Parquet glob pattern for the given view name."""
        from glob import glob as globfn

        # Convention: data/<source>/<view>/**/*.parquet  or  data/<view>.parquet
        candidates = [
            str(self._data_dir / view / "**" / "*.parquet"),
            str(self._data_dir / f"{view}.parquet"),
            str(self._data_dir / "nport" / view / "**" / "*.parquet"),
            str(self._data_dir / "ncen" / view / "**" / "*.parquet"),
            str(self._data_dir / "reference" / f"{view}.parquet"),
        ]
        for pattern in candidates:
            matches = globfn(pattern, recursive=True)
            if matches:
                return pattern
        return None
