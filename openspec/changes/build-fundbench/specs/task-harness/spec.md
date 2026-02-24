## ADDED Requirements

### Requirement: YAML task loading and validation
The task loader SHALL parse YAML task files, validate them against the Pydantic task schema, and return typed `TaskDefinition` objects. The loader MUST support loading a single task file or an entire directory tree.

#### Scenario: Load single task
- **WHEN** `task_loader.load("tasks/tier2/fa-04.yaml")` is called
- **THEN** it returns a validated `TaskDefinition` object with all fields typed and parameters unresolved

#### Scenario: Load all tasks from directory
- **WHEN** `task_loader.load_all("tasks/")` is called
- **THEN** it recursively discovers all `.yaml` files, validates each, and returns a list of `TaskDefinition` objects sorted by tier then domain

#### Scenario: Duplicate task ID detection
- **WHEN** two YAML files define the same `id` value
- **THEN** the loader SHALL raise a `DuplicateTaskError` listing both file paths

### Requirement: Data requirement resolution and context injection
The context injector SHALL resolve each task's `data_requirements` by querying the active backend, serialize the results as JSON-compatible lists of dicts, and inject them into the task prompt template.

#### Scenario: Resolve data requirements
- **WHEN** a task requires `fund_reported_info` filtered by `series_id` and `period_of_report`
- **THEN** the injector queries the backend with the resolved filter and columns, and stores the result set keyed by view name

#### Scenario: Inject data into prompt
- **WHEN** data requirements are resolved and the prompt template references `{fund_reported_info}`
- **THEN** the rendered prompt contains the serialized data as a formatted JSON table

#### Scenario: Data limit enforcement
- **WHEN** a data requirement specifies `limit: 500`
- **THEN** at most 500 rows SHALL be returned from the backend, ordered by the view's default sort

#### Scenario: Join resolution
- **WHEN** a data requirement has `filter: {join: fund_reported_info.accession_no}`
- **THEN** the injector SHALL resolve the join by first querying `fund_reported_info` to get `accession_no` values, then using those values as the filter for the dependent view

### Requirement: Agent orchestration
The runner SHALL send the rendered prompt to the configured agent, collect the response, enforce the token budget, and pass the response to the evaluator.

#### Scenario: Single task execution
- **WHEN** `runner.run_task(task, agent)` is called
- **THEN** the runner resolves data, renders the prompt, calls `agent.run(prompt, max_tokens)`, collects the response, and returns a `TaskResult` containing the agent output, token usage, and wall-clock time

#### Scenario: Token budget enforcement
- **WHEN** the agent's response exceeds the token budget (`human_time_minutes × 500` tokens)
- **THEN** the runner SHALL terminate the agent call, mark the task result as `budget_exceeded`, and score it as 0

#### Scenario: Agent error handling
- **WHEN** the agent raises an exception (API timeout, rate limit, etc.)
- **THEN** the runner SHALL retry once after a 30-second delay, and if the second attempt fails, record the task result as `agent_error` with the exception message

### Requirement: Batch benchmark execution
The runner SHALL support executing all tasks in a directory against a specified agent, with configurable concurrency, and output a JSON results file.

#### Scenario: Full benchmark run
- **WHEN** `python scripts/run_benchmark.py --model claude-opus-4-6 --tasks tasks/ --output results/run.json` is executed
- **THEN** the system loads all tasks, runs each against the specified agent, evaluates results, and writes a JSON file containing per-task scores and aggregate metrics

#### Scenario: Concurrent execution
- **WHEN** `--concurrency 5` is specified
- **THEN** up to 5 tasks SHALL execute concurrently using asyncio, with results collected as tasks complete

#### Scenario: Resume interrupted run
- **WHEN** a results file already exists at the output path and `--resume` is specified
- **THEN** the runner SHALL skip tasks that already have results in the file and only execute remaining tasks

### Requirement: Single task validation
The system SHALL provide `scripts/validate_task.py` that loads one task YAML, resolves its data, renders the prompt, and optionally runs it against an agent to verify end-to-end correctness.

#### Scenario: Validate without agent
- **WHEN** `python scripts/validate_task.py tasks/tier2/fa-04.yaml --verbose` is run without agent configuration
- **THEN** the system validates the YAML schema, resolves data requirements, renders the prompt, and prints the rendered prompt and gold answer summary (does not call any agent)

#### Scenario: Validate with agent
- **WHEN** `python scripts/validate_task.py tasks/tier2/fa-04.yaml --agent claude-opus-4-6` is run
- **THEN** the system executes the full pipeline (load → resolve → prompt → agent → evaluate) and prints the detailed score breakdown
