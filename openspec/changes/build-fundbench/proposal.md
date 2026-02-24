## Why

No existing AI benchmark covers fund accounting and investment operations — the back-office work of NAV calculation, reconciliation, corporate action processing, and regulatory reporting. Existing finance benchmarks (FinBen, FinanceBench, InvestorBench) focus on equity research, sentiment analysis, or trading signals. FundBench fills this gap with 50 real-world tasks across 6 domains, grounded in actual SEC regulatory filings, with objectively verifiable gold answers and human-calibrated difficulty tiers.

## What Changes

- **New project from scratch**: Build the complete FundBench benchmark framework
- Add SEC EDGAR data ingest pipeline (N-PORT, N-CEN, XBRL, 13F) converting public filings to Parquet and DuckDB
- Add reference data ingest (Treasury yield curves, Fed H.15 rates, OpenFIGI security master, Fama-French factors)
- Add pluggable data backend supporting DuckDB (local/in-memory), MotherDuck (cloud), and Postgres
- Add backend-agnostic logical schema with views: `fund_reported_info`, `investment_or_security`, `interest_rate_risk`, `fund_structure`, `security_master`, `yield_curves`, `fx_rates`
- Add YAML-based task definition format with parameterized data requirements, gold answers, and decomposed rubrics
- Add 50 benchmark tasks across 6 domains (Fund Accounting, Reconciliation, Corporate Actions, Investment Operations, Performance & Analytics, Regulatory Reporting) in 3 difficulty tiers
- Add task harness: YAML loader, data requirement resolver/context injector, agent runner, and rubric-based evaluator
- Add agent adapters for Claude and OpenAI models
- Add scoring system supporting exact match, numerical tolerance, table aggregates, set precision/recall, and LLM-as-judge modes
- Add benchmark runner script with leaderboard output (overall score, time horizon, numerical accuracy, domain breakdown, tier progression, cost-accuracy frontier)
- Add anti-contamination controls: post-2024 data, parameterized tasks, synthetic fund aliases, gold answer hashing, quarterly rotation

## Capabilities

### New Capabilities

- `data-ingest`: SEC EDGAR download and ETL pipeline — N-PORT, N-CEN, XBRL, 13F, N-PX filing ingestion into partitioned Parquet files, plus reference data (Treasury, H.15, OpenFIGI, Fama-French)
- `data-backend`: Pluggable storage layer with strategy pattern — env-var-driven backend selection (DuckDB local, DuckDB in-memory, MotherDuck, Postgres), backend-agnostic logical schema with identical views across all backends
- `task-format`: YAML task definition schema — task metadata, parameterized data requirements, prompt templates, gold answers with typed tolerances, decomposed evaluation rubrics, and anti-contamination controls
- `task-harness`: Benchmark execution engine — YAML task loading/validation, data requirement resolution and context injection into agent prompts, agent orchestration loop, and result collection
- `evaluation`: Scoring and grading system — rubric-based auto-grader (exact match, tolerance, table aggregate, set precision/recall), LLM-as-judge for qualitative rubrics, per-task and aggregate scoring, leaderboard generation with 6 reporting dimensions
- `agent-adapters`: Model integration layer — base agent interface, Claude adapter, OpenAI adapter for running benchmark tasks against different LLM providers
- `benchmark-tasks`: The 50 task definitions across 6 domains and 3 tiers — Fund Accounting (10), Reconciliation (8), Corporate Actions (8), Investment Operations (8), Performance & Analytics (8), Regulatory Reporting (8)

### Modified Capabilities

_(none — greenfield project)_

## Impact

- **Dependencies**: Python 3.10+, DuckDB, requests, PyYAML, pydantic (validation), anthropic SDK, openai SDK; optional: motherduck, psycopg2
- **Data**: ~4GB DuckDB file from SEC EDGAR public data (2022-2024, 12 quarters N-PORT). Data directory gitignored; seeded via scripts
- **External APIs**: SEC EDGAR (no auth, rate-limited with User-Agent), OpenFIGI (free tier, 25 req/min), Treasury fiscal data API (no auth), Fed H.15 (no auth), Anthropic API, OpenAI API
- **Repository structure**: New Python package `fundbench/` with `data/`, `harness/`, `agents/` subpackages; `ingest/` scripts; `tasks/` YAML files organized by tier; `gold_answers/` versioned; `scripts/` for setup and benchmark execution
