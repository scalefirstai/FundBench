## 1. Project Scaffolding

- [x] 1.1 Create `pyproject.toml` with package metadata, Python 3.10+ requirement, and dependency groups: core (duckdb, pyyaml, pydantic, jinja2, requests), agents (anthropic, openai), backends (motherduck, psycopg2), and dev (pytest, ruff)
- [x] 1.2 Create package directory structure: `fundbench/__init__.py`, `fundbench/data/__init__.py`, `fundbench/harness/__init__.py`, `fundbench/agents/__init__.py`
- [x] 1.3 Create `ingest/` directory with empty `__init__.py` and placeholder scripts
- [x] 1.4 Create `tasks/tier1/`, `tasks/tier2/`, `tasks/tier3/` directories
- [x] 1.5 Create `gold_answers/` directory
- [x] 1.6 Create `scripts/` directory with placeholder scripts
- [x] 1.7 Create `.gitignore` with entries for `data/`, `results/`, `*.duckdb`, `__pycache__`, `.env`
- [x] 1.8 Create `LICENSE` (Apache 2.0)

## 2. Data Backend — Schema and Protocol

- [x] 2.1 Implement `fundbench/data/schema.py` with logical view definitions: column names, types, and default sort orders for all 7 views (`fund_reported_info`, `investment_or_security`, `interest_rate_risk`, `fund_structure`, `security_master`, `yield_curves`, `fx_rates`)
- [x] 2.2 Implement `fundbench/data/backends/base.py` with `DataBackend` Protocol (query method signature, get_connection), `AgentResponse` dataclass, `TokenUsage` dataclass, and custom exceptions (`ViewNotFoundError`, `ConfigurationError`)
- [x] 2.3 Implement `fundbench/data/backends/duckdb_backend.py` — DuckDB local file backend implementing the `DataBackend` Protocol with filter-to-SQL translation and column projection
- [x] 2.4 Implement `fundbench/data/backends/duckdb_mem_backend.py` — DuckDB in-memory backend that loads Parquet subsets per task
- [x] 2.5 Implement `fundbench/data/backends/motherduck_backend.py` — MotherDuck cloud backend using `MOTHERDUCK_TOKEN`
- [x] 2.6 Implement `fundbench/data/backends/postgres_backend.py` — Postgres backend using `DATABASE_URL`
- [x] 2.7 Implement `fundbench/data/context.py` with `get_backend()` factory function that reads `FUNDBENCH_BACKEND` env var, defaults to `duckdb`, caches singleton instance, and raises `ConfigurationError` for missing credentials
- [x] 2.8 Write tests for backend protocol compliance: verify all backends return consistent column names and types for each logical view

## 3. Data Ingest Pipeline

- [x] 3.1 Implement `ingest/nport_ingest.py` — download N-PORT quarterly ZIPs from SEC EDGAR, extract TSV files, convert to partitioned Parquet (`data/nport/<table>/year=YYYY/quarter=Q/`), with `--year`, `--quarter`, `--force` flags, SEC-compliant User-Agent header, and rate limiting
- [x] 3.2 Implement `ingest/ncen_ingest.py` — download N-CEN quarterly ZIPs, extract TSV, convert to Parquet (`data/ncen/year=YYYY/quarter=Q/`)
- [x] 3.3 Implement `ingest/xbrl_ingest.py` — download XBRL financial data, normalize to standardized columns, output Parquet (`data/xbrl/year=YYYY/quarter=Q/`)
- [x] 3.4 Implement `ingest/reference_ingest.py` with `--source` subcommands: `treasury` (yield curves API → `yield_curves.parquet`), `h15` (Fed H.15 CSV → `fx_rates.parquet`), `openfigi` (batch CUSIP lookup → `security_master.parquet` with 25 req/min rate limiting), `fama-french` (CSV download → `fama_french.parquet`)
- [x] 3.5 Implement `ingest/build_duckdb.py` — read all Parquet files, create tables in `data/fundbench.duckdb`, create the 7 logical views per `schema.py`, add indexes on primary keys, print row counts per view
- [x] 3.6 Implement `scripts/seed_database.sh` — orchestrate full pipeline: run all ingest scripts for 2022Q1–2024Q4 date range, then run `build_duckdb.py`, with `--start-year` and `--end-year` options
- [x] 3.7 Write integration tests for ingest: verify N-PORT Parquet output has expected schema, verify DuckDB views are queryable after build

## 4. Task Format — Pydantic Models

- [x] 4.1 Implement `fundbench/harness/models.py` with Pydantic models: `DataRequirement` (view, filter, columns, limit, join), `GoldAnswer` (type, expected, tolerance_abs, tolerance_pct, row_count, expected_aggregate), `RubricItem` (id, description, points, auto_gradeable, checks, notes), `Evaluation` (method, max_score, rubrics), `AntiContamination` (min_filing_date, rotate_params_quarterly, synthetic_fund_alias), `TaskDefinition` (all fields from YAML schema spec)
- [x] 4.2 Implement parameter resolution logic: resolve `${PARAM_NAME}` placeholders in filters against `task_params`, raise `ParameterResolutionError` for missing params
- [x] 4.3 Implement filter operator handling: support `gte`, `lte` range operators, `join` cross-view references, and direct equality filters
- [x] 4.4 Write unit tests for Pydantic models: valid task round-trips, invalid task rejection with specific error messages, parameter resolution, filter operators

## 5. Task Harness — Loader, Injector, Runner

- [x] 5.1 Implement `fundbench/harness/task_loader.py` — `load(path)` for single YAML file, `load_all(directory)` for recursive directory discovery, Pydantic validation, duplicate ID detection across all loaded tasks
- [x] 5.2 Implement `fundbench/harness/context_injector.py` — resolve `data_requirements` against the active backend: resolve parameters, execute queries, handle join dependencies (query parent view first, use result values to filter dependent view), serialize results as JSON-compatible dicts
- [x] 5.3 Implement prompt rendering: use Jinja2 to render `task_prompt` template with injected data tables and `task_params`, apply synthetic fund alias substitution, enforce `min_filing_date` check on resolved data
- [x] 5.4 Implement `fundbench/harness/runner.py` — `run_task(task, agent)`: resolve data → render prompt → call agent with token budget (`human_time_minutes × 500`) → return `TaskResult` with output, usage, timing, and status (success/budget_exceeded/agent_error). Include single retry with 30s delay on agent error
- [x] 5.5 Implement batch execution in runner: `run_all(tasks, agent, concurrency)` using asyncio semaphore for concurrency control, `--resume` support (skip tasks with existing results in output file), JSON results output
- [x] 5.6 Write unit tests for task loader (valid/invalid YAML, duplicate IDs), context injector (parameter resolution, join resolution, limit enforcement), and prompt rendering (template substitution, alias replacement)

## 6. Agent Adapters

- [x] 6.1 Implement `fundbench/agents/base_agent.py` with `BaseAgent` Protocol definition, `AgentResponse` dataclass (`content`, `tool_calls`, `usage: TokenUsage`, `elapsed_seconds`), `TokenUsage` dataclass (`input_tokens`, `output_tokens`)
- [x] 6.2 Implement `fundbench/agents/claude_agent.py` — `ClaudeAgent` class using `anthropic` SDK: reads `ANTHROPIC_API_KEY`, async `run()` method calling messages API, populates `AgentResponse` with token usage from API response
- [x] 6.3 Implement `fundbench/agents/openai_agent.py` — `OpenAIAgent` class using `openai` SDK: reads `OPENAI_API_KEY`, async `run()` method calling chat completions API, populates `AgentResponse` with token usage
- [x] 6.4 Implement `fundbench/agents/registry.py` — agent registry mapping model name patterns to adapter classes (e.g., `claude-*` → `ClaudeAgent`, `gpt-*` → `OpenAIAgent`), `get_agent(model_name)` factory, `register(pattern, cls)` for custom adapters, `UnknownModelError` for unrecognized names
- [x] 6.5 Write unit tests for agent registry (pattern matching, unknown model error, custom registration) and mock-based tests for adapter response parsing

## 7. Evaluation Framework

- [x] 7.1 Implement `fundbench/harness/output_parser.py` — extract structured data from agent free-text responses: scalar values from prose (regex-based number extraction), markdown table parsing to list of dicts, boolean flag extraction, set identification (lists of CUSIPs, break descriptions, etc.)
- [x] 7.2 Implement `fundbench/harness/evaluator.py` — rubric-decomposed scoring engine: iterate rubric items, dispatch to appropriate grader per type, sum awarded points, return `EvaluationResult` with per-item pass/fail and total score
- [x] 7.3 Implement exact match grader: case-insensitive, whitespace-trimmed string comparison
- [x] 7.4 Implement numerical tolerance graders: absolute tolerance (`abs(result - gold) <= tol`) and relative tolerance (`abs(result - gold) / abs(gold) <= tol`)
- [x] 7.5 Implement table aggregate grader: verify row count and column sum within tolerance
- [x] 7.6 Implement set precision/recall grader: compute P/R against gold set, compare against rubric threshold
- [x] 7.7 Implement LLM-as-judge grader: construct structured judge prompt with agent output + rubric criteria + notes, call judge model at temperature=0, parse pass/fail verdict, log reasoning
- [x] 7.8 Implement check expression evaluator: parse and evaluate rubric `checks` expressions (e.g., `abs(month_end_total_fee - 847320.55) <= 100`) against extracted agent outputs
- [x] 7.9 Implement `fundbench/harness/leaderboard.py` — compute 6 leaderboard dimensions from `EvaluationResult` list: overall weighted score, time horizon (HCAST 50% interpolation), numerical RMSE (bps), domain breakdown, tier pass rates, cost per task. Output as JSON
- [x] 7.10 Write unit tests for each grader type with known gold/agent pairs, output parser extraction, and leaderboard computation

## 8. CLI Scripts

- [x] 8.1 Implement `scripts/run_benchmark.py` — CLI entrypoint: `--model`, `--tasks` (directory), `--output` (JSON path), `--concurrency`, `--resume`, `--judge-model` flags. Orchestrates load → run → evaluate → leaderboard pipeline
- [x] 8.2 Implement `scripts/validate_task.py` — CLI entrypoint: positional task YAML path, `--verbose` (print rendered prompt + gold summary), `--agent` (run full pipeline including evaluation). Exits 0 on valid, 1 on schema error, 2 on data resolution error
- [x] 8.3 Implement `scripts/rotate_params.py` — CLI entrypoint: `--quarter` (e.g., 2025Q2). Iterates tasks with `rotate_params_quarterly: true`, generates new `task_params` for the specified quarter, recomputes gold answers, writes new version directories
- [x] 8.4 Write integration tests for `validate_task.py` with a sample task YAML

## 9. Benchmark Tasks — Phase 0 Pilot (5 Tier 1 tasks)

- [x] 9.1 Author task YAML `tasks/tier1/fa-01.yaml` — NAV Cross-Verification: data requirements, prompt template, gold answers, rubric (10pts)
- [x] 9.2 Author task YAML `tasks/tier1/fa-02.yaml` — Share Class NAV Allocation
- [x] 9.3 Author task YAML `tasks/tier1/fa-03.yaml` — Expense Ratio Back-Calculation
- [x] 9.4 Author task YAML `tasks/tier1/rec-01.yaml` — Position Reconciliation Break Identification, including synthetic custodian file generator with deterministic break injection (seed-based PRNG)
- [x] 9.5 Author task YAML `tasks/tier1/rec-02.yaml` — Cash Reconciliation with FX Breaks
- [x] 9.6 Compute and store gold answers for all 5 pilot tasks in `gold_answers/{task_id}/1.0/gold.json`
- [x] 9.7 Run `validate_task.py` on all 5 pilot tasks to verify end-to-end schema validation, data resolution, and prompt rendering

## 10. Benchmark Tasks — Remaining Tier 1 (10 tasks)

- [x] 10.1 Author task YAMLs for remaining Tier 1: `ca-01.yaml` (Stock Split), `ca-02.yaml` (Cash Dividend), `ops-01.yaml` (Trade Lifecycle), `ops-02.yaml` (FX Conversion), `perf-01.yaml` (TWR), `perf-04.yaml` (Risk-Adjusted Metrics), `reg-01.yaml` (N-PORT Data Quality)
- [x] 10.2 Implement synthetic data generators for OPS-01 (trade file from N-PORT positions) and REC tasks (custodian files with injected breaks)
- [x] 10.3 Compute and store gold answers for all remaining Tier 1 tasks
- [x] 10.4 Validate all 15 Tier 1 tasks with `validate_task.py`

## 11. Benchmark Tasks — Tier 2 (25 tasks)

- [x] 11.1 Author Fund Accounting Tier 2 tasks: `fa-04.yaml` (Management Fee Accrual), `fa-05.yaml` (Performance Fee HWM), `fa-06.yaml` (Income Distribution), `fa-07.yaml` (Master-Feeder Audit)
- [x] 11.2 Author Reconciliation Tier 2 tasks: `rec-03.yaml` (Pricing Discrepancy), `rec-04.yaml` (Corporate Action Break), `rec-05.yaml` (Multi-Custodian), `rec-06.yaml` (Aged Break)
- [x] 11.3 Author Corporate Actions Tier 2 tasks: `ca-03.yaml` (Rights Issue), `ca-04.yaml` (M&A Cash-Out), `ca-05.yaml` (Spin-Off), `ca-06.yaml` (Tender Offer), `ca-07.yaml` (Bond Maturity)
- [x] 11.4 Author Investment Operations Tier 2 tasks: `ops-03.yaml` (Futures P&L), `ops-04.yaml` (Option Expiry), `ops-05.yaml` (Failed Trade), `ops-06.yaml` (Multi-Account Allocation), `ops-07.yaml` (SWIFT Parsing)
- [x] 11.5 Author Performance & Analytics Tier 2 tasks: `perf-02.yaml` (MWR/IRR), `perf-03.yaml` (Brinson Attribution), `perf-05.yaml` (Tracking Error), `perf-07.yaml` (Factor Decomposition), `perf-08.yaml` (Peer Group Ranking)
- [x] 11.6 Author Regulatory Tier 2 tasks: `reg-02.yaml` (Liquidity Audit), `reg-03.yaml` (N-PORT XML), `reg-04.yaml` (13F Report), `reg-05.yaml` (XBRL Cross-Check), `reg-06.yaml` (Swing Pricing), `reg-07.yaml` (Proxy Voting)
- [x] 11.7 Implement synthetic data generators for Tier 2 tasks requiring them (SWIFT messages for OPS-07, IBOR files for REC tasks, block trade files for OPS-06)
- [x] 11.8 Compute and store gold answers for all 25 Tier 2 tasks
- [x] 11.9 Validate all 25 Tier 2 tasks with `validate_task.py`

## 12. Benchmark Tasks — Tier 3 (10 tasks)

- [x] 12.1 Author Tier 3 tasks: `fa-08.yaml` (Side Pocket NAV), `fa-09.yaml` (Equalisation Reserve), `fa-10.yaml` (Month-End Close), `rec-07.yaml` (IBOR vs ABOR), `rec-08.yaml` (OTC Derivatives Tri-Party), `ca-08.yaml` (Voluntary/Mandatory Classification), `ops-08.yaml` (Trade Lifecycle Audit), `perf-06.yaml` (GIPS Composite), `reg-08.yaml` (Regulatory Stress Package)
- [x] 12.2 Implement synthetic data generators for Tier 3 tasks (IBOR positions, OTC trade capture, counterparty confirms, SWIFT messages for OPS-08)
- [x] 12.3 Compute and store gold answers for all 10 Tier 3 tasks (flag non-auto-gradeable rubric items for LLM-as-judge)
- [x] 12.4 Validate all 10 Tier 3 tasks with `validate_task.py`
- [x] 12.5 Run full benchmark suite (all 50 tasks) with `validate_task.py --verbose` to verify end-to-end data resolution and prompt rendering for every task

## 13. End-to-End Integration and Hardening

- [x] 13.1 Run a full benchmark against Claude Opus using `run_benchmark.py` with all 50 tasks and verify JSON output contains all 6 leaderboard dimensions
- [ ] 13.2 Run a full benchmark against an OpenAI model to verify the OpenAI adapter works end-to-end
- [x] 13.3 Verify backend switching: run 5 pilot tasks against DuckDB local, then DuckDB in-memory, and confirm identical scores
- [x] 13.4 Verify `--resume` flag: interrupt a benchmark run, resume, and confirm no duplicate task execution
- [x] 13.5 Verify anti-contamination: confirm all task data uses post-2024 filings, synthetic aliases appear in rendered prompts, and gold answer hashes are stable
