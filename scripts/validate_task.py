#!/usr/bin/env python3
"""CLI: validate a single task YAML file."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys

from fundbench.data.context import get_backend, reset_backend
from fundbench.harness.context_injector import enforce_min_filing_date, resolve_data
from fundbench.harness.evaluator import evaluate_task
from fundbench.harness.models import TaskValidationError
from fundbench.harness.prompt_renderer import render_prompt
from fundbench.harness.task_loader import load

logger = logging.getLogger("fundbench")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a FundBench task YAML")
    parser.add_argument("task_path", help="Path to task YAML file")
    parser.add_argument("--verbose", action="store_true", help="Print rendered prompt + gold summary")
    parser.add_argument("--agent", default=None, help="Run full pipeline with agent model name")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )

    # Step 1: Load and validate schema
    try:
        task = load(args.task_path)
        logger.info("Schema valid: %s (%s)", task.id, task.title)
    except TaskValidationError as e:
        logger.error("Schema error: %s", e)
        return 1
    except FileNotFoundError as e:
        logger.error("File not found: %s", e)
        return 1

    # Step 2: Resolve data
    try:
        backend = get_backend()
        data = resolve_data(task, backend)
        enforce_min_filing_date(task, data)
        for view, rows in data.items():
            logger.info("  %s: %d rows", view, len(rows))
    except Exception as e:
        logger.error("Data resolution error: %s", e)
        return 2

    # Step 3: Render prompt
    try:
        prompt = render_prompt(task, data)
        if args.verbose:
            print("\n=== RENDERED PROMPT ===")
            print(prompt)
            print("\n=== GOLD ANSWERS ===")
            for key, gold in task.gold_answers.items():
                print(f"  {key}: {gold.model_dump_json()}")
    except Exception as e:
        logger.error("Prompt rendering error: %s", e)
        return 2

    # Step 4: Optionally run with agent
    if args.agent:
        from fundbench.agents.registry import get_agent
        from fundbench.harness.runner import run_task

        agent = get_agent(args.agent)
        result = asyncio.run(run_task(task, agent, backend))
        logger.info("Agent result: status=%s tokens=%d", result.status, result.usage.total_tokens)
        if result.status == "success":
            ev = evaluate_task(task, result.output)
            logger.info("Score: %s/%s", ev.total_score, ev.max_score)
            for rr in ev.rubric_results:
                logger.info("  %s: %s (%s pts)", rr.rubric_id, "PASS" if rr.passed else "FAIL", rr.awarded_points)

    logger.info("Validation complete for %s", task.id)
    reset_backend()
    return 0


if __name__ == "__main__":
    sys.exit(main())
