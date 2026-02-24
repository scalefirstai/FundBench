"""Backend factory — reads FUNDBENCH_BACKEND and returns the appropriate DataBackend."""

from __future__ import annotations

import logging
import os
from typing import Any

from fundbench.data.backends.base import ConfigurationError

logger = logging.getLogger(__name__)

# Singleton cache
_backend_instance: Any | None = None


def get_backend() -> Any:
    """Return the active DataBackend instance (singleton per process).

    Reads ``FUNDBENCH_BACKEND`` env var.  Supported values:

    * ``duckdb`` (default) — local DuckDB file at ``data/fundbench.duckdb``
    * ``duckdb_mem`` — in-memory DuckDB loading Parquet subsets
    * ``motherduck`` — MotherDuck cloud (requires ``MOTHERDUCK_TOKEN``)
    * ``postgres`` — Postgres (requires ``DATABASE_URL``)

    Raises ``ConfigurationError`` for unknown backend names or missing credentials.
    """
    global _backend_instance
    if _backend_instance is not None:
        return _backend_instance

    backend_name = os.environ.get("FUNDBENCH_BACKEND", "").strip().lower()

    if not backend_name:
        logger.warning(
            "FUNDBENCH_BACKEND not set — defaulting to 'duckdb'. "
            "Set the env var explicitly to suppress this warning."
        )
        backend_name = "duckdb"

    if backend_name == "duckdb":
        from fundbench.data.backends.duckdb_backend import DuckDBBackend

        _backend_instance = DuckDBBackend()

    elif backend_name == "duckdb_mem":
        from fundbench.data.backends.duckdb_mem_backend import DuckDBMemBackend

        _backend_instance = DuckDBMemBackend()

    elif backend_name == "motherduck":
        from fundbench.data.backends.motherduck_backend import MotherDuckBackend

        _backend_instance = MotherDuckBackend()

    elif backend_name == "postgres":
        from fundbench.data.backends.postgres_backend import PostgresBackend

        _backend_instance = PostgresBackend()

    else:
        raise ConfigurationError(
            f"Unknown backend '{backend_name}'. "
            f"Supported: duckdb, duckdb_mem, motherduck, postgres"
        )

    return _backend_instance


def reset_backend() -> None:
    """Clear the cached backend instance (for testing)."""
    global _backend_instance
    if _backend_instance is not None:
        try:
            _backend_instance.close()
        except Exception:
            pass
    _backend_instance = None
