"""Context injector — resolve data requirements against the active backend."""

from __future__ import annotations

import logging
from typing import Any

from fundbench.data.backends.base import FilterClause, resolve_filters
from fundbench.harness.models import (
    DataRequirement,
    ParameterResolutionError,
    TaskDefinition,
    resolve_params,
)

logger = logging.getLogger(__name__)


def resolve_data(
    task: TaskDefinition,
    backend: Any,
) -> dict[str, list[dict[str, Any]]]:
    """Resolve all data_requirements for *task* against *backend*.

    Returns a dict mapping view name to list-of-dicts query results.

    Join dependencies are resolved in order: if a requirement has a ``join``
    field (e.g. ``fund_reported_info.accession_no``), the parent view must
    have been resolved earlier in the list.  The join column values are
    extracted from the parent result and used as an ``in`` filter.
    """
    results: dict[str, list[dict[str, Any]]] = {}

    for req in task.data_requirements:
        # Resolve ${PARAM} placeholders in filters
        resolved_filter = resolve_params(req.filter, task.task_params)

        # Handle join dependencies
        join_ref = resolved_filter.pop("join", None) or req.join
        filter_clauses = resolve_filters(resolved_filter)

        if join_ref:
            filter_clauses = _resolve_join(join_ref, results, filter_clauses)

        rows = backend.query(
            req.view,
            filters=filter_clauses if filter_clauses else None,
            columns=req.columns,
            limit=req.limit,
        )
        results[req.view] = rows
        logger.debug("Resolved %s: %d rows", req.view, len(rows))

    return results


def _resolve_join(
    join_ref: str,
    resolved: dict[str, list[dict[str, Any]]],
    existing_clauses: list[FilterClause],
) -> list[FilterClause]:
    """Resolve a join reference like ``fund_reported_info.accession_no``.

    Extracts the column values from the already-resolved parent view
    and creates an ``in`` filter clause.
    """
    parts = join_ref.split(".")
    if len(parts) != 2:
        raise ParameterResolutionError(
            f"Invalid join reference '{join_ref}' — expected 'view.column'"
        )
    parent_view, join_col = parts

    if parent_view not in resolved:
        raise ParameterResolutionError(
            f"Join reference '{join_ref}' — parent view '{parent_view}' "
            f"has not been resolved yet (must appear earlier in data_requirements)"
        )

    parent_rows = resolved[parent_view]
    join_values = list({row[join_col] for row in parent_rows if join_col in row})

    if not join_values:
        logger.warning("Join on %s produced no values", join_ref)
        return existing_clauses

    return existing_clauses + [
        FilterClause(column=join_col, op="in", value=join_values)
    ]


def enforce_min_filing_date(
    task: TaskDefinition,
    data: dict[str, list[dict[str, Any]]],
) -> None:
    """Verify all resolved data respects the anti_contamination.min_filing_date.

    Raises ``ValueError`` if any row has a date prior to the minimum.
    """
    min_date = task.anti_contamination.min_filing_date
    if not min_date:
        return

    date_columns = ("period_of_report", "date")
    for view_name, rows in data.items():
        for row in rows:
            for col in date_columns:
                if col in row and row[col] is not None:
                    if str(row[col]) < min_date:
                        raise ValueError(
                            f"Anti-contamination violation: {view_name}.{col}="
                            f"'{row[col]}' is before min_filing_date '{min_date}'"
                        )
