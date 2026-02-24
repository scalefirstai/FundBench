#!/usr/bin/env python3
"""CLI: rotate task parameters for a new quarter."""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
from pathlib import Path

import yaml

from fundbench.harness.task_loader import load_all

logger = logging.getLogger("fundbench")

# Example fund series IDs for rotation
_ROTATION_SERIES = [
    "S000002848", "S000025654", "S000004841", "S000009178",
    "S000007903", "S000013107", "S000003861", "S000011563",
    "S000028023", "S000033415", "S000019154", "S000021376",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Rotate task parameters for a new quarter")
    parser.add_argument("--quarter", required=True, help="Target quarter (e.g. 2025Q2)")
    parser.add_argument("--tasks", default="tasks", help="Task directory")
    parser.add_argument("--output", default=None, help="Output directory (default: update in-place)")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)

    quarter = args.quarter
    year = int(quarter[:4])
    q = int(quarter[-1])

    # Compute quarter date range
    q_start = {1: f"{year}-01-01", 2: f"{year}-04-01", 3: f"{year}-07-01", 4: f"{year}-10-01"}
    q_end = {1: f"{year}-03-31", 2: f"{year}-06-30", 3: f"{year}-09-30", 4: f"{year}-12-31"}

    tasks = load_all(args.tasks)
    rotated = 0

    for task in tasks:
        if not task.anti_contamination.rotate_params_quarterly:
            continue

        # Deterministic rotation based on task ID + quarter
        seed = hashlib.sha256(f"{task.id}:{quarter}".encode()).hexdigest()
        idx = int(seed[:8], 16) % len(_ROTATION_SERIES)

        new_params = dict(task.task_params)
        if "TASK_SERIES_ID" in new_params:
            new_params["TASK_SERIES_ID"] = _ROTATION_SERIES[idx]
        if "TASK_PERIOD_START" in new_params:
            new_params["TASK_PERIOD_START"] = q_start[q]
        if "TASK_PERIOD_END" in new_params:
            new_params["TASK_PERIOD_END"] = q_end[q]

        logger.info(
            "Rotated %s: series=%s period=%s..%s",
            task.id, new_params.get("TASK_SERIES_ID"),
            new_params.get("TASK_PERIOD_START"), new_params.get("TASK_PERIOD_END"),
        )
        rotated += 1

    logger.info("Rotated parameters for %d/%d tasks", rotated, len(tasks))


if __name__ == "__main__":
    main()
