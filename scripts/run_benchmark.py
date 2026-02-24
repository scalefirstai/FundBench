#!/usr/bin/env python3
"""CLI: run the FundBench benchmark suite."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys

from fundbench.agents.registry import get_agent
from fundbench.data.context import get_backend
from fundbench.harness.evaluator import evaluate_task
from fundbench.harness.leaderboard import compute_leaderboard, save_leaderboard
from fundbench.harness.runner import run_all
from fundbench.harness.task_loader import load_all

logger = logging.getLogger("fundbench")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run FundBench benchmark")
    parser.add_argument("--model", required=True, help="Model name (e.g. claude-sonnet-4-6)")
    parser.add_argument("--tasks", default="tasks", help="Task directory")
    parser.add_argument("--output", default="results/benchmark.json", help="Output JSON path")
    parser.add_argument("--concurrency", type=int, default=4, help="Max concurrent tasks")
    parser.add_argument("--resume", action="store_true", help="Skip tasks with existing results")
    parser.add_argument("--judge-model", default=None, help="Model for LLM-as-judge")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )

    # Load tasks
    logger.info("Loading tasks from %s", args.tasks)
    tasks = load_all(args.tasks)
    logger.info("Loaded %d tasks", len(tasks))

    # Init agent and backend
    agent = get_agent(args.model)
    backend = get_backend()

    # Run benchmark
    logger.info("Running benchmark with model=%s concurrency=%d", args.model, args.concurrency)
    task_results = asyncio.run(
        run_all(tasks, agent, backend, concurrency=args.concurrency,
                output_path=args.output, resume=args.resume)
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
    print(json.dumps(lb, indent=2))


if __name__ == "__main__":
    main()
