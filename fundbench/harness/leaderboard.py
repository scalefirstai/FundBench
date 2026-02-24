"""Leaderboard — compute 6 reporting dimensions from evaluation results."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from fundbench.harness.evaluator import EvaluationResult
from fundbench.harness.models import TaskDefinition
from fundbench.harness.runner import TaskResult


# Tier weights for overall score
_TIER_WEIGHTS = {1: 1.0, 2: 1.5, 3: 2.0}


def compute_leaderboard(
    tasks: list[TaskDefinition],
    eval_results: list[EvaluationResult],
    task_results: list[TaskResult],
) -> dict[str, Any]:
    """Compute a leaderboard entry with 6 dimensions.

    Returns a JSON-serializable dict with:
    - overall_score: weighted score across tiers
    - time_horizon_minutes: 50% completion interpolation (HCAST-style)
    - numerical_rmse_bps: RMSE of numerical answers in basis points
    - domain_scores: dict of 6 domain sub-scores
    - tier_pass_rates: dict of 3 tier pass rates
    - cost_per_task_usd: list of per-task token costs
    """
    task_map = {t.id: t for t in tasks}
    eval_map = {e.task_id: e for e in eval_results}
    result_map = {r.task_id: r for r in task_results}

    # 1. Overall weighted score
    weighted_sum = 0.0
    weight_total = 0.0
    for t in tasks:
        ev = eval_map.get(t.id)
        if ev is None:
            continue
        tier_weight = _TIER_WEIGHTS.get(t.tier, 1.0)
        if ev.max_score > 0:
            frac = ev.total_score / ev.max_score
        else:
            frac = 0.0
        weighted_sum += frac * tier_weight
        weight_total += tier_weight

    overall_score = (weighted_sum / weight_total * 100) if weight_total > 0 else 0.0

    # 2. Tier pass rates
    tier_counts: dict[int, list[bool]] = {1: [], 2: [], 3: []}
    for t in tasks:
        ev = eval_map.get(t.id)
        if ev is None:
            continue
        passed = ev.total_score >= ev.max_score * 0.5  # 50% threshold for "pass"
        tier_counts.setdefault(t.tier, []).append(passed)

    tier_pass_rates = {}
    for tier in (1, 2, 3):
        counts = tier_counts.get(tier, [])
        if counts:
            tier_pass_rates[f"tier_{tier}"] = sum(counts) / len(counts)
        else:
            tier_pass_rates[f"tier_{tier}"] = 0.0

    # 3. Time horizon (HCAST 50% interpolation)
    time_horizon = _compute_time_horizon(tasks, eval_map)

    # 4. Domain scores
    domain_scores: dict[str, dict[str, float]] = {}
    for t in tasks:
        ev = eval_map.get(t.id)
        if ev is None:
            continue
        domain = t.domain
        if domain not in domain_scores:
            domain_scores[domain] = {"total": 0.0, "max": 0.0}
        domain_scores[domain]["total"] += ev.total_score
        domain_scores[domain]["max"] += ev.max_score

    domain_pcts = {}
    for domain, scores in domain_scores.items():
        if scores["max"] > 0:
            domain_pcts[domain] = scores["total"] / scores["max"] * 100
        else:
            domain_pcts[domain] = 0.0

    # 5. Cost per task (approx — using $0.003 per 1K input, $0.015 per 1K output)
    cost_per_task = []
    for t in tasks:
        tr = result_map.get(t.id)
        if tr is None:
            cost_per_task.append({"task_id": t.id, "cost_usd": 0.0})
            continue
        cost = (tr.usage.input_tokens / 1000 * 0.003) + (tr.usage.output_tokens / 1000 * 0.015)
        cost_per_task.append({
            "task_id": t.id,
            "cost_usd": round(cost, 4),
            "input_tokens": tr.usage.input_tokens,
            "output_tokens": tr.usage.output_tokens,
        })

    # 6. Numerical RMSE (placeholder — would require per-answer comparison)
    numerical_rmse_bps = 0.0

    return {
        "overall_score": round(overall_score, 2),
        "time_horizon_minutes": round(time_horizon, 1),
        "numerical_rmse_bps": round(numerical_rmse_bps, 2),
        "domain_scores": domain_pcts,
        "tier_pass_rates": tier_pass_rates,
        "cost_per_task_usd": cost_per_task,
    }


def _compute_time_horizon(
    tasks: list[TaskDefinition],
    eval_map: dict[str, EvaluationResult],
) -> float:
    """Compute HCAST-style time horizon: the human-time at which 50% completion is achieved.

    Sorts tasks by human_time_minutes, computes cumulative pass rate,
    and interpolates to find the 50% crossing point.
    """
    # Sort by difficulty (human time)
    sorted_tasks = sorted(tasks, key=lambda t: t.human_time_minutes)

    if not sorted_tasks:
        return 0.0

    cumulative_passed = 0
    total = len(sorted_tasks)
    prev_rate = 0.0
    prev_time = 0.0

    for i, t in enumerate(sorted_tasks):
        ev = eval_map.get(t.id)
        if ev and ev.total_score >= ev.max_score * 0.5:
            cumulative_passed += 1
        rate = cumulative_passed / (i + 1)

        if rate >= 0.5 and prev_rate < 0.5:
            # Linear interpolation
            if rate != prev_rate:
                frac = (0.5 - prev_rate) / (rate - prev_rate)
                return prev_time + frac * (t.human_time_minutes - prev_time)
            return t.human_time_minutes

        prev_rate = rate
        prev_time = t.human_time_minutes

    # If never hit 50%, return max time
    return sorted_tasks[-1].human_time_minutes if sorted_tasks else 0.0


def save_leaderboard(leaderboard: dict[str, Any], path: str | Path) -> None:
    """Write leaderboard JSON to *path*."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(leaderboard, f, indent=2)
