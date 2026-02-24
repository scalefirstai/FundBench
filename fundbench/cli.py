"""CLI entry points for FundBench.

Registered in pyproject.toml as:
  fundbench-run      → fundbench.cli:run_benchmark_main
  fundbench-validate → fundbench.cli:validate_task_main
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys

logger = logging.getLogger("fundbench")


# ---------------------------------------------------------------------------
# fundbench-run
# ---------------------------------------------------------------------------


def run_benchmark_main(argv: list[str] | None = None) -> None:
    """Run the full FundBench benchmark suite."""
    parser = argparse.ArgumentParser(
        prog="fundbench-run",
        description="Run the FundBench benchmark against an LLM agent.",
    )
    parser.add_argument(
        "--model", required=True,
        help="Model name pattern (e.g. claude-sonnet-4-20250514, gpt-4o)",
    )
    parser.add_argument(
        "--tasks", default="tasks",
        help="Directory containing task YAML files (default: tasks)",
    )
    parser.add_argument(
        "--output", default="results/benchmark.json",
        help="Path for results JSON output (default: results/benchmark.json)",
    )
    parser.add_argument(
        "--concurrency", type=int, default=4,
        help="Max concurrent tasks (default: 4)",
    )
    parser.add_argument(
        "--resume", action="store_true",
        help="Skip tasks that already have results in the output file",
    )
    parser.add_argument(
        "--judge-model", default=None,
        help="Model for LLM-as-judge grading of non-auto-gradeable rubrics",
    )
    parser.add_argument(
        "--tier", type=int, choices=[1, 2, 3], default=None,
        help="Only run tasks from this tier",
    )
    parser.add_argument(
        "--domain", default=None,
        help="Only run tasks from this domain (e.g. fund_accounting)",
    )
    parser.add_argument(
        "--task-id", default=None,
        help="Run a single task by ID (e.g. FA-01)",
    )
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )

    from fundbench.agents.registry import get_agent
    from fundbench.data.context import get_backend
    from fundbench.harness.evaluator import evaluate_task
    from fundbench.harness.leaderboard import compute_leaderboard, save_leaderboard
    from fundbench.harness.runner import run_all
    from fundbench.harness.task_loader import load_all

    # Load tasks
    logger.info("Loading tasks from %s", args.tasks)
    tasks = load_all(args.tasks)
    logger.info("Loaded %d tasks", len(tasks))

    # Apply filters
    if args.tier is not None:
        tasks = [t for t in tasks if t.tier == args.tier]
        logger.info("Filtered to tier %d: %d tasks", args.tier, len(tasks))

    if args.domain is not None:
        tasks = [t for t in tasks if t.domain == args.domain]
        logger.info("Filtered to domain %s: %d tasks", args.domain, len(tasks))

    if args.task_id is not None:
        tasks = [t for t in tasks if t.id == args.task_id]
        if not tasks:
            logger.error("Task ID '%s' not found", args.task_id)
            sys.exit(1)

    if not tasks:
        logger.error("No tasks matched the given filters")
        sys.exit(1)

    # Init agent and backend
    agent = get_agent(args.model)
    backend = get_backend()

    # Run benchmark
    logger.info(
        "Running benchmark: model=%s tasks=%d concurrency=%d",
        args.model, len(tasks), args.concurrency,
    )
    task_results = asyncio.run(
        run_all(
            tasks, agent, backend,
            concurrency=args.concurrency,
            output_path=args.output,
            resume=args.resume,
        )
    )

    # Evaluate
    logger.info("Evaluating results")
    eval_results = []
    for task in tasks:
        tr = next((r for r in task_results if r.task_id == task.id), None)
        if tr and tr.status == "success":
            ev = evaluate_task(task, tr.output)
            eval_results.append(ev)

    # Leaderboard
    lb = compute_leaderboard(tasks, eval_results, task_results)
    leaderboard_path = args.output.replace(".json", "_leaderboard.json")
    save_leaderboard(lb, leaderboard_path)
    logger.info("Leaderboard saved to %s", leaderboard_path)

    # Summary
    print(json.dumps(lb, indent=2))


# ---------------------------------------------------------------------------
# fundbench-validate
# ---------------------------------------------------------------------------


def validate_task_main(argv: list[str] | None = None) -> None:
    """Validate a single task YAML: schema, data resolution, prompt rendering."""
    parser = argparse.ArgumentParser(
        prog="fundbench-validate",
        description="Validate a FundBench task YAML file (and optionally run it).",
    )
    parser.add_argument("task_path", help="Path to task YAML file")
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="Print rendered prompt and gold answer summary",
    )
    parser.add_argument(
        "--agent", default=None,
        help="Run the full pipeline with this model (e.g. claude-sonnet-4-20250514)",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )

    from fundbench.data.context import get_backend, reset_backend
    from fundbench.harness.context_injector import enforce_min_filing_date, resolve_data
    from fundbench.harness.evaluator import evaluate_task
    from fundbench.harness.models import TaskValidationError
    from fundbench.harness.prompt_renderer import render_prompt
    from fundbench.harness.task_loader import load

    # Step 1: Load and validate schema
    try:
        task = load(args.task_path)
        logger.info("Schema valid: %s (%s)", task.id, task.title)
    except TaskValidationError as exc:
        logger.error("Schema error: %s", exc)
        sys.exit(1)
    except FileNotFoundError as exc:
        logger.error("File not found: %s", exc)
        sys.exit(1)

    # Step 2: Resolve data
    try:
        backend = get_backend()
        data = resolve_data(task, backend)
        enforce_min_filing_date(task, data)
        for view, rows in data.items():
            logger.info("  %s: %d rows", view, len(rows))
    except Exception as exc:
        logger.error("Data resolution error: %s", exc)
        sys.exit(2)

    # Step 3: Render prompt
    try:
        prompt = render_prompt(task, data)
        if args.verbose:
            print("\n=== RENDERED PROMPT ===")
            print(prompt)
            print("\n=== GOLD ANSWERS ===")
            for key, gold in task.gold_answers.items():
                print(f"  {key}: {gold.model_dump_json()}")
    except Exception as exc:
        logger.error("Prompt rendering error: %s", exc)
        sys.exit(2)

    # Step 4: Optionally run with agent
    if args.agent:
        from fundbench.agents.registry import get_agent
        from fundbench.harness.runner import run_task

        agent = get_agent(args.agent)
        result = asyncio.run(run_task(task, agent, backend))
        logger.info(
            "Agent result: status=%s tokens=%d elapsed=%.1fs",
            result.status, result.usage.total_tokens, result.elapsed_seconds,
        )

        if result.status == "success":
            ev = evaluate_task(task, result.output)
            logger.info("Score: %s/%s", ev.total_score, ev.max_score)
            for rr in ev.rubric_results:
                status = "PASS" if rr.passed else "FAIL"
                logger.info(
                    "  %s: %s  %.1f/%.1f pts  %s",
                    rr.rubric_id, status, rr.awarded_points, rr.max_points,
                    rr.description,
                )
            if ev.needs_judge:
                logger.info("Rubrics needing LLM/human judge: %s", ev.needs_judge)
        elif result.error:
            logger.error("Agent error: %s", result.error)

    logger.info("Validation complete for %s", task.id)
    reset_backend()
