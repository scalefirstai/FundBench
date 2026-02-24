## ADDED Requirements

### Requirement: Rubric-decomposed scoring
The evaluator SHALL score each task by evaluating every rubric item independently. The total task score is the sum of points awarded across all rubric items. Each rubric item is scored as all-or-nothing (full points or zero) for auto-gradeable items.

#### Scenario: Full score on all rubric items
- **WHEN** an agent output passes all rubric checks for a task with `max_score: 10` and four rubric items (2+3+3+2 points)
- **THEN** the evaluator SHALL return a total score of 10 with each rubric item marked as passed

#### Scenario: Partial credit
- **WHEN** an agent output passes rubric items r1 (2pts) and r3 (3pts) but fails r2 (3pts) and r4 (2pts)
- **THEN** the evaluator SHALL return a total score of 5 with per-item pass/fail details

### Requirement: Exact match scoring
The evaluator SHALL support `exact_match` scoring for string values (CUSIPs, LEIs, boolean flags, set membership). Comparison SHALL be case-insensitive and whitespace-trimmed.

#### Scenario: CUSIP exact match
- **WHEN** the gold answer is CUSIP `037833100` and the agent outputs `037833100`
- **THEN** the evaluator SHALL mark the check as passed

#### Scenario: Case-insensitive match
- **WHEN** the gold answer is `true` and the agent outputs `True`
- **THEN** the evaluator SHALL mark the check as passed

### Requirement: Numerical tolerance scoring
The evaluator SHALL support absolute tolerance (`tolerance_abs`) and relative tolerance (`tolerance_pct`) comparisons for numerical outputs.

#### Scenario: Absolute tolerance pass
- **WHEN** the gold answer is `847320.55` with `tolerance_abs: 100` and the agent outputs `847380.00`
- **THEN** the evaluator SHALL mark the check as passed (delta = $59.45 < $100)

#### Scenario: Absolute tolerance fail
- **WHEN** the gold answer is `847320.55` with `tolerance_abs: 100` and the agent outputs `848000.00`
- **THEN** the evaluator SHALL mark the check as failed (delta = $679.45 > $100)

#### Scenario: Relative tolerance
- **WHEN** the gold answer is `0.0523` with `tolerance_pct: 0.01` and the agent outputs `0.0524`
- **THEN** the evaluator SHALL mark the check as passed (relative error = 0.19% < 1%)

### Requirement: Table aggregate scoring
The evaluator SHALL support table-type gold answers by verifying row count and aggregate value (sum of the key column) against expected values with tolerance.

#### Scenario: Table with correct row count and aggregate
- **WHEN** the gold answer expects `row_count: 31` and `expected_aggregate: 847320.55` with `tolerance_pct: 0.01`, and the agent outputs a 31-row table with sum `847315.20`
- **THEN** the evaluator SHALL mark the check as passed

#### Scenario: Table with wrong row count
- **WHEN** the gold answer expects `row_count: 31` and the agent outputs a 30-row table
- **THEN** the evaluator SHALL mark the check as failed regardless of the aggregate value

### Requirement: Set precision and recall scoring
The evaluator SHALL support set-type gold answers by computing precision and recall of the agent's identified items against the gold set.

#### Scenario: Perfect identification
- **WHEN** the gold set contains 3 breaks and the agent identifies exactly those 3 breaks
- **THEN** the evaluator SHALL report precision=1.0, recall=1.0, and mark the check as passed

#### Scenario: Partial identification with false positives
- **WHEN** the gold set contains 3 breaks, the agent identifies 2 correct breaks plus 1 false positive
- **THEN** the evaluator SHALL report precision=0.67, recall=0.67, and mark the check as failed if the rubric requires precision >= 0.9

### Requirement: LLM-as-judge scoring
The evaluator SHALL support LLM-as-judge scoring for non-auto-gradeable rubric items. The judge receives the agent's output, the rubric item description, the `notes` field, and a structured scoring prompt. The judge returns a pass/fail decision with reasoning.

#### Scenario: LLM judge evaluation
- **WHEN** a rubric item has `auto_gradeable: false` and `notes: 'Verify day-count convention used consistently'`
- **THEN** the evaluator SHALL construct a structured prompt with the agent output and rubric criteria, send it to the configured judge model (temperature=0), parse the pass/fail verdict, and log the judge's reasoning

#### Scenario: Judge model configuration
- **WHEN** the benchmark is run with `--judge-model claude-sonnet-4-6`
- **THEN** all LLM-as-judge evaluations SHALL use that model

### Requirement: Agent output parsing
The evaluator SHALL parse structured data from the agent's free-text response. It MUST extract scalar values, tables (from markdown or JSON), boolean flags, and sets of identified items.

#### Scenario: Extract scalar from prose
- **WHEN** the agent writes "The total management fee for the month is $847,320.55"
- **THEN** the evaluator SHALL extract the numeric value `847320.55` for comparison against the gold answer

#### Scenario: Extract table from markdown
- **WHEN** the agent outputs a markdown table with columns `[date, aum_usd, fee_tier_bps, daily_accrual_usd]`
- **THEN** the evaluator SHALL parse the table into a list of dicts for row count and aggregate validation

### Requirement: Leaderboard generation
The evaluator SHALL produce a JSON leaderboard entry with 6 reporting dimensions: overall weighted score (Tier 1×1.0, Tier 2×1.5, Tier 3×2.0), time horizon (50% completion interpolation), numerical accuracy (RMSE in basis points), domain breakdown (6 sub-scores), tier progression (T1/T2/T3 pass rates), and per-task token usage for cost-accuracy frontier.

#### Scenario: Generate leaderboard entry
- **WHEN** all 50 tasks have been scored
- **THEN** the evaluator SHALL compute all 6 dimensions and output a JSON object with keys `overall_score`, `time_horizon_minutes`, `numerical_rmse_bps`, `domain_scores` (dict of 6), `tier_pass_rates` (dict of 3), and `cost_per_task_usd` (list)

#### Scenario: Time horizon computation
- **WHEN** Tier 1 pass rate is 80%, Tier 2 is 40%, and Tier 3 is 10%
- **THEN** the time horizon SHALL be the interpolated human-time at which the model achieves 50% task completion across the full difficulty spectrum
