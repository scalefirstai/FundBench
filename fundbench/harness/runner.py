"""Task runner — orchestrate data resolution, prompt rendering, and agent execution."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from fundbench.agents.base_agent import AgentResponse, TokenUsage
from fundbench.harness.context_injector import enforce_min_filing_date, resolve_data
from fundbench.harness.models import TaskDefinition
from fundbench.harness.prompt_renderer import render_prompt

logger = logging.getLogger(__name__)


@dataclass
class TaskResult:
    """Result of running a single task."""

    task_id: str
    status: str  # "success" | "budget_exceeded" | "agent_error"
    output: str = ""
    usage: TokenUsage = field(default_factory=TokenUsage)
    elapsed_seconds: float = 0.0
    error: str | None = None


async def run_task(
    task: TaskDefinition,
    agent: Any,
    backend: Any,
) -> TaskResult:
    """Run a single task: resolve data -> render prompt -> call agent.

    Token budget is ``human_time_minutes * 500`` tokens.
    On agent error, retries once after 30s.
    """
    token_budget = int(task.human_time_minutes * 500)
    t0 = time.monotonic()

    try:
        # Resolve data
        data = resolve_data(task, backend)
        enforce_min_filing_date(task, data)

        # Render prompt
        prompt = render_prompt(task, data)

        # Call agent (with one retry on error)
        response: AgentResponse | None = None
        for attempt in range(2):
            try:
                response = await agent.run(prompt, max_tokens=token_budget)
                break
            except Exception as e:
                if attempt == 0:
                    logger.warning(
                        "Agent error on %s (attempt 1), retrying in 30s: %s",
                        task.id, e,
                    )
                    await asyncio.sleep(30)
                else:
                    raise

        if response is None:
            return TaskResult(
                task_id=task.id,
                status="agent_error",
                error="No response after retries",
                elapsed_seconds=time.monotonic() - t0,
            )

        # Check token budget
        if response.usage.total_tokens > token_budget:
            return TaskResult(
                task_id=task.id,
                status="budget_exceeded",
                output=response.content,
                usage=response.usage,
                elapsed_seconds=time.monotonic() - t0,
            )

        return TaskResult(
            task_id=task.id,
            status="success",
            output=response.content,
            usage=response.usage,
            elapsed_seconds=time.monotonic() - t0,
        )

    except Exception as e:
        logger.exception("Error running task %s", task.id)
        return TaskResult(
            task_id=task.id,
            status="agent_error",
            error=str(e),
            elapsed_seconds=time.monotonic() - t0,
        )


async def run_all(
    tasks: list[TaskDefinition],
    agent: Any,
    backend: Any,
    *,
    concurrency: int = 4,
    output_path: str | Path | None = None,
    resume: bool = False,
) -> list[TaskResult]:
    """Run all tasks with concurrency control.

    If *resume* is True and *output_path* exists, skip tasks that already
    have results in the output file.
    """
    # Load existing results if resuming
    completed_ids: set[str] = set()
    existing_results: list[dict[str, Any]] = []
    if resume and output_path:
        output_file = Path(output_path)
        if output_file.exists():
            with open(output_file) as f:
                existing_results = json.load(f)
            completed_ids = {r["task_id"] for r in existing_results}
            logger.info("Resuming: %d tasks already completed", len(completed_ids))

    # Filter to remaining tasks
    remaining = [t for t in tasks if t.id not in completed_ids]
    logger.info("Running %d tasks (concurrency=%d)", len(remaining), concurrency)

    # Run with semaphore for concurrency control
    semaphore = asyncio.Semaphore(concurrency)
    results: list[TaskResult] = []

    async def _run_one(task: TaskDefinition) -> TaskResult:
        async with semaphore:
            logger.info("Starting task %s", task.id)
            result = await run_task(task, agent, backend)
            logger.info("Completed task %s: %s", task.id, result.status)
            return result

    task_results = await asyncio.gather(*[_run_one(t) for t in remaining])
    results.extend(task_results)

    # Write results
    if output_path:
        all_results = existing_results + [
            {
                "task_id": r.task_id,
                "status": r.status,
                "output": r.output,
                "input_tokens": r.usage.input_tokens,
                "output_tokens": r.usage.output_tokens,
                "elapsed_seconds": r.elapsed_seconds,
                "error": r.error,
            }
            for r in results
        ]
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, "w") as f:
            json.dump(all_results, f, indent=2)
        logger.info("Results written to %s", output_file)

    return results
