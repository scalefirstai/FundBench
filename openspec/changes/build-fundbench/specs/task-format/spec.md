## ADDED Requirements

### Requirement: YAML task schema
Each benchmark task SHALL be defined in a single YAML file located at `tasks/{tier}/{domain}-{nn}.yaml`. The schema SHALL be validated by Pydantic models before execution.

#### Scenario: Valid task file structure
- **WHEN** a task YAML file is loaded
- **THEN** it MUST contain the required fields: `id`, `version`, `tier` (1|2|3), `domain`, `skill`, `title`, `human_time_minutes`, `data_requirements`, `task_prompt`, `gold_answers`, and `evaluation`

#### Scenario: Invalid task file
- **WHEN** a task YAML file is missing a required field or has an invalid value (e.g., tier=4)
- **THEN** the loader SHALL raise a `TaskValidationError` with a message identifying the specific field and constraint violated

### Requirement: Parameterized data requirements
Each task SHALL declare its data requirements as a list of logical view queries with parameterized filters. Parameters use `${PARAM_NAME}` syntax and are resolved from the task's `task_params` section at runtime.

#### Scenario: Parameter resolution
- **WHEN** a task has `filter: {series_id: '${TASK_SERIES_ID}'}` and `task_params: {TASK_SERIES_ID: 'S000025654'}`
- **THEN** the resolved filter SHALL be `{series_id: 'S000025654'}`

#### Scenario: Missing parameter
- **WHEN** a data requirement references `${UNDEFINED_PARAM}` and no matching key exists in `task_params`
- **THEN** the system SHALL raise a `ParameterResolutionError` before executing the task

#### Scenario: Filter operators
- **WHEN** a filter uses range operators `gte` and `lte` (e.g., `period_of_report: {gte: '2024-07-01', lte: '2024-07-31'}`)
- **THEN** the backend SHALL return only rows where the column value falls within the inclusive range

### Requirement: Gold answer definitions
Each task SHALL define gold answers with typed expectations. Each gold answer entry MUST specify a `type` (scalar, boolean, table, set) and the appropriate tolerance or comparison method.

#### Scenario: Scalar gold answer with absolute tolerance
- **WHEN** a gold answer has `type: scalar`, `expected: 847320.55`, `tolerance_abs: 100.00`
- **THEN** the evaluator SHALL accept any result where `abs(result - 847320.55) <= 100.00`

#### Scenario: Table gold answer
- **WHEN** a gold answer has `type: table`, `row_count: 31`, `tolerance_pct: 0.01`, `expected_aggregate: 847320.55`
- **THEN** the evaluator SHALL verify the result table has exactly 31 rows and the aggregate (sum of the key column) is within 0.01% of 847320.55

#### Scenario: Boolean gold answer
- **WHEN** a gold answer has `type: boolean`, `expected: true`
- **THEN** the evaluator SHALL accept only an exact boolean match

### Requirement: Evaluation rubric definition
Each task SHALL define an `evaluation` section with `method: rubric_decomposed`, a `max_score`, and a list of rubric items. Each rubric item MUST have `id`, `description`, `points`, `auto_gradeable` (boolean), and `checks` (list of expressions for auto-gradeable items).

#### Scenario: Auto-gradeable rubric item
- **WHEN** a rubric item has `auto_gradeable: true` and `checks: ['abs(month_end_total_fee - 847320.55) <= 100']`
- **THEN** the evaluator SHALL evaluate the check expression against the agent's output and award the item's points if the check passes

#### Scenario: Human-review rubric item
- **WHEN** a rubric item has `auto_gradeable: false`
- **THEN** the evaluator SHALL flag the item for LLM-as-judge or human review and include the item's `notes` field as guidance

### Requirement: Anti-contamination metadata
Each task SHALL include an `anti_contamination` section with `min_filing_date` (ensuring post-training-cutoff data), `rotate_params_quarterly` (boolean), and `synthetic_fund_alias` (the display name used in the prompt instead of the real fund name).

#### Scenario: Post-cutoff enforcement
- **WHEN** a task specifies `min_filing_date: '2024-01-01'`
- **THEN** the harness SHALL verify that all resolved data has a filing or reporting date on or after 2024-01-01 before injecting it into the prompt

#### Scenario: Synthetic alias in prompt
- **WHEN** a task has `synthetic_fund_alias: 'PacificRidge Equity Income Fund'`
- **THEN** the task prompt template SHALL use the synthetic alias instead of the actual fund series name from the data

### Requirement: Task prompt template
Each task SHALL define a `task_prompt` field containing a Jinja2-compatible template string. The template receives resolved data tables and task parameters as context variables.

#### Scenario: Prompt rendering
- **WHEN** the harness renders the task prompt with resolved data `{series_name: "Vanguard 500", total_assets: 532000000000}` and `task_params`
- **THEN** the rendered prompt SHALL contain the substituted values and be ready to send to the agent
