"""Prompt renderer — render task_prompt template with injected data."""

from __future__ import annotations

import json
from typing import Any

import jinja2

from fundbench.harness.models import TaskDefinition


def render_prompt(
    task: TaskDefinition,
    data: dict[str, list[dict[str, Any]]],
) -> str:
    """Render the task prompt template with resolved data and params.

    The Jinja2 template receives:
    * Each view name as a variable containing the list-of-dicts data
    * All ``task_params`` as individual variables
    * A ``data_json`` helper that serializes a view's data to pretty JSON
    """
    # Build template context
    context: dict[str, Any] = {}

    # Inject data tables
    for view_name, rows in data.items():
        context[view_name] = rows

    # Inject task params
    context.update(task.task_params)

    # Apply synthetic fund alias if configured
    alias = task.anti_contamination.synthetic_fund_alias
    if alias:
        context["synthetic_fund_alias"] = alias
        # Replace real fund name in data with alias
        for view_name, rows in data.items():
            for row in rows:
                if "series_name" in row and row["series_name"]:
                    row["series_name"] = alias

    # Helper: format data as JSON for prompt injection
    def data_json(view_name: str) -> str:
        if view_name in data:
            return json.dumps(data[view_name], indent=2, default=str)
        return "[]"

    context["data_json"] = data_json

    # Render with Jinja2
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    try:
        template = env.from_string(task.task_prompt)
        return template.render(**context)
    except jinja2.UndefinedError as e:
        raise ValueError(f"Prompt template error: {e}") from e
