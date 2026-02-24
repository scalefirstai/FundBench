"""DataBackend Protocol and shared types for FundBench data layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------


class ConfigurationError(Exception):
    """Raised when a backend cannot be configured (missing credentials, etc.)."""


class ParameterResolutionError(Exception):
    """Raised when a task parameter placeholder cannot be resolved."""


# Re-export ViewNotFoundError from schema so consumers can import from here.
from fundbench.data.schema import ViewNotFoundError  # noqa: E402


# ---------------------------------------------------------------------------
# Filter types
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FilterClause:
    """A single filter predicate: column <op> value.

    Supported operators: ``eq``, ``gte``, ``lte``, ``in``, ``like``.
    """

    column: str
    op: str  # "eq" | "gte" | "lte" | "in" | "like"
    value: Any

    def __post_init__(self) -> None:
        allowed = {"eq", "gte", "lte", "in", "like"}
        if self.op not in allowed:
            raise ValueError(
                f"Unsupported filter operator '{self.op}'. Allowed: {sorted(allowed)}"
            )


def resolve_filters(raw_filter: dict[str, Any]) -> list[FilterClause]:
    """Convert a raw filter dict (from task YAML) into a list of FilterClause.

    Simple key-value pairs become ``eq`` filters.  Dict values with ``gte``/
    ``lte`` keys become range filters.  The special key ``join`` is skipped
    (handled separately by the context injector).
    """
    clauses: list[FilterClause] = []
    for key, value in raw_filter.items():
        if key == "join":
            continue
        if isinstance(value, dict):
            for op, v in value.items():
                clauses.append(FilterClause(column=key, op=op, value=v))
        else:
            clauses.append(FilterClause(column=key, op="eq", value=value))
    return clauses


# ---------------------------------------------------------------------------
# DataBackend Protocol
# ---------------------------------------------------------------------------


@runtime_checkable
class DataBackend(Protocol):
    """Protocol that all FundBench data backends must satisfy."""

    def query(
        self,
        view: str,
        *,
        filters: list[FilterClause] | None = None,
        columns: list[str] | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Query a logical view, returning rows as list of dicts.

        Parameters
        ----------
        view:
            One of the 7 logical view names defined in ``schema.py``.
        filters:
            Optional filter clauses to restrict rows.
        columns:
            Optional column projection.  ``None`` returns all columns.
        limit:
            Optional row limit.

        Raises
        ------
        ViewNotFoundError
            If *view* is not a recognized view name.
        """
        ...

    def get_connection(self) -> Any:
        """Return the underlying database connection object."""
        ...

    def close(self) -> None:
        """Release any resources held by the backend."""
        ...
