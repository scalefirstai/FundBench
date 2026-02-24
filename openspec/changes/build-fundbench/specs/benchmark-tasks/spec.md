## ADDED Requirements

### Requirement: Task taxonomy coverage
The benchmark SHALL contain exactly 50 task YAML files covering 6 domains: Fund Accounting (FA, 10 tasks), Reconciliation (REC, 8 tasks), Corporate Actions (CA, 8 tasks), Investment Operations (OPS, 8 tasks), Performance & Analytics (PERF, 8 tasks), and Regulatory Reporting (REG, 8 tasks).

#### Scenario: Complete domain coverage
- **WHEN** all task files in `tasks/` are loaded
- **THEN** there SHALL be exactly 50 valid tasks, with the correct count per domain: FA=10, REC=8, CA=8, OPS=8, PERF=8, REG=8

### Requirement: Tier distribution
Tasks SHALL be distributed across 3 difficulty tiers based on empirically measured human expert completion time: Tier 1 (5–20 min, 15 tasks), Tier 2 (20–90 min, 25 tasks), Tier 3 (90–480 min, 10 tasks).

#### Scenario: Tier 1 task count
- **WHEN** tasks are filtered by `tier: 1`
- **THEN** exactly 15 tasks SHALL be returned, each with `human_time_minutes` between 5 and 20

#### Scenario: Tier 2 task count
- **WHEN** tasks are filtered by `tier: 2`
- **THEN** exactly 25 tasks SHALL be returned, each with `human_time_minutes` between 20 and 90

#### Scenario: Tier 3 task count
- **WHEN** tasks are filtered by `tier: 3`
- **THEN** exactly 10 tasks SHALL be returned, each with `human_time_minutes` between 90 and 480

### Requirement: Task file organization
Task YAML files SHALL be stored at `tasks/tier{N}/{domain}-{nn}.yaml` where N is the tier number (1/2/3), domain is the lowercase domain prefix (fa/rec/ca/ops/perf/reg), and nn is the zero-padded task number within the domain.

#### Scenario: File path convention
- **WHEN** task FA-04 (Tier 2) is stored
- **THEN** its file path SHALL be `tasks/tier2/fa-04.yaml`

#### Scenario: Task ID matches filename
- **WHEN** a task file is named `fa-04.yaml`
- **THEN** its `id` field SHALL be `FA-04`

### Requirement: Gold answer versioning
Each task's pre-computed gold answer SHALL be stored at `gold_answers/{task_id}/{version}/gold.json` where `version` matches the task YAML's `version` field. The gold JSON SHALL contain all expected values in their typed format.

#### Scenario: Gold answer file exists for each task
- **WHEN** a task with `id: FA-04` and `version: '1.0'` is loaded
- **THEN** a corresponding file SHALL exist at `gold_answers/FA-04/1.0/gold.json` containing the expected scalar, table, and boolean values

#### Scenario: Gold answer consistency
- **WHEN** the gold answer file is loaded and compared to the task YAML's `gold_answers` section
- **THEN** all expected values SHALL match exactly (gold.json is the source of truth for evaluation)

### Requirement: Synthetic data generation for reconciliation tasks
Reconciliation domain tasks (REC-01 through REC-08) SHALL use synthetic counterparty files derived from actual N-PORT data with programmatically introduced breaks. The break generation MUST be deterministic (seeded PRNG) and reproducible.

#### Scenario: Deterministic break injection
- **WHEN** the synthetic data generator creates a custodian file for REC-01 with seed=42
- **THEN** exactly 3 breaks SHALL be introduced at deterministic positions with deterministic magnitudes, and re-running with the same seed produces identical breaks

#### Scenario: Break types
- **WHEN** synthetic files are generated for reconciliation tasks
- **THEN** breaks SHALL cover the types: quantity difference, price difference, currency mismatch, missing position, and timing difference (as appropriate per task)

### Requirement: Human timing metadata
Every task SHALL include `human_time_minutes` measured as the median of three independent timings by a domain expert (CFA/CAIA-level or equivalent with >5 years fund operations experience). The `human_validator` field SHALL describe the expert's credentials.

#### Scenario: Timing metadata present
- **WHEN** any task YAML is loaded
- **THEN** `human_time_minutes` SHALL be a positive integer and `human_validator` SHALL be a non-empty string describing the expert's qualifications

### Requirement: Quarterly parameter rotation
Tasks with `anti_contamination.rotate_params_quarterly: true` SHALL have their `task_params` (series_id, period dates) rotated each calendar quarter. A rotation script SHALL generate new parameters and recompute gold answers for the rotated parameters.

#### Scenario: Parameter rotation
- **WHEN** `python scripts/rotate_params.py --quarter 2025Q2` is run
- **THEN** all tasks with `rotate_params_quarterly: true` SHALL have their `task_params` updated to use 2025Q2 filing data, and gold answers SHALL be recomputed and written to new version directories
