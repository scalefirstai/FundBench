## Context

FundBench is a greenfield Python project — an AI benchmark for fund accounting and investment operations. It ingests public SEC filing data, stores it in a pluggable database backend, defines 50 benchmark tasks as YAML files, runs them against LLM agents, and scores outputs against gold answers using decomposed rubrics. The primary users are AI researchers evaluating model performance on real financial operations tasks.

The project has no existing codebase. The requirements spec defines the full repository structure, data schemas, task taxonomy, and evaluation methodology. This design addresses how to architect the system for maintainability, extensibility, and a smooth researcher experience.

## Goals / Non-Goals

**Goals:**

- One-command data setup: `bash scripts/seed_database.sh` downloads all SEC data and builds the DuckDB file
- One-command benchmark run: `python scripts/run_benchmark.py --model <name>` evaluates a model and outputs a leaderboard entry
- Single-task validation: `python scripts/validate_task.py <task.yaml>` tests one task end-to-end
- Backend-agnostic tasks: switching `FUNDBENCH_BACKEND` env var changes the storage layer with zero task YAML modifications
- Extensible agent adapters: adding a new LLM provider requires implementing one class with a single `run(prompt) -> response` method
- Reproducible scoring: given the same data version and task YAML, every run produces identical gold comparisons

**Non-Goals:**

- Real-time data streaming or live SEC filing monitoring
- A web UI or dashboard — output is JSON files and CLI reports
- Fine-tuning or training models — this is evaluation only
- Supporting non-Python agent frameworks (initial release)
- Hosting a public evaluation service — researchers run locally or on their own infra

## Decisions

### D1: Python package structure — flat namespace under `fundbench/`

**Decision:** Single installable package `fundbench` with subpackages `data`, `harness`, `agents`. Ingest scripts live outside the package in `ingest/`.

**Rationale:** Keeps the installed package focused on runtime (harness + evaluation). Ingest is a one-time setup step, not a runtime dependency. Researchers who download pre-built DuckDB files never need the ingest code.

**Alternatives considered:**
- Monorepo with separate packages (over-engineered for this scope)
- Everything in one flat package (loses separation between setup and runtime)

### D2: Backend abstraction — Protocol class with env-var dispatch

**Decision:** Define a `DataBackend` Protocol with methods `query(view, filter, columns) -> list[dict]` and `get_connection() -> Connection`. A factory function reads `FUNDBENCH_BACKEND` and returns the appropriate implementation. All backends expose the same logical views defined in `schema.py`.

**Rationale:** Strategy pattern keeps task code completely backend-agnostic. Protocol (not ABC) allows duck-typing and avoids inheritance complexity. Env-var dispatch is the simplest configuration mechanism and works in CI, local dev, and cloud.

**Alternatives considered:**
- SQLAlchemy ORM (heavy dependency, overkill for read-only analytical queries)
- Direct DuckDB-only (blocks team sharing via MotherDuck and production validation via Postgres)

### D3: Task data injection — harness resolves data, agent receives JSON tables

**Decision:** The agent never queries the database. The harness resolves each task's `data_requirements` against the backend, serializes results as JSON tables, and injects them into the prompt template. The agent reasons over the provided data.

**Rationale:** Prevents backend-specific SQL from leaking into agent outputs. Makes tasks truly backend-agnostic. Ensures reproducibility — same data in, same evaluation regardless of backend. Aligns with the spec's stated design.

**Alternatives considered:**
- Give agents direct DB access (introduces SQL variation across models, makes scoring harder)
- CSV/Parquet file injection (JSON is more natural in LLM prompts)

### D4: Task YAML validation — Pydantic models with strict schema

**Decision:** Define Pydantic models for the full task YAML schema: `TaskDefinition`, `DataRequirement`, `GoldAnswer`, `EvaluationRubric`. The task loader validates every YAML file against these models before execution. Invalid tasks fail fast with clear error messages.

**Rationale:** Catches malformed tasks before they hit the agent. Pydantic gives typed access to all task fields throughout the harness. Schema is self-documenting.

**Alternatives considered:**
- JSON Schema validation (less integrated with Python runtime, no typed models)
- Ad-hoc dict access (error-prone, no validation)

### D5: Evaluation — rubric-decomposed scoring with pluggable graders

**Decision:** Each task defines rubric items. Each rubric item declares `auto_gradeable: true/false`. Auto-gradeable items are scored by typed comparators (exact match, tolerance_abs, tolerance_rel, table_aggregate, set_precision_recall). Non-auto-gradeable items use LLM-as-judge with a structured prompt. Final score is sum of rubric item points.

**Rationale:** Decomposed rubrics give partial credit and diagnostic insight into where models fail. The auto/manual split keeps most scoring deterministic while allowing qualitative assessment where needed.

**Alternatives considered:**
- Single pass/fail per task (loses diagnostic value)
- All LLM-as-judge (non-deterministic, expensive)

### D6: Agent adapter interface — minimal async protocol

**Decision:** Base agent protocol: `async def run(self, prompt: str, max_tokens: int) -> AgentResponse`. `AgentResponse` contains `content: str`, `tool_calls: list`, `usage: TokenUsage`. Each provider adapter (Claude, OpenAI) implements this protocol with provider-specific SDK calls.

**Rationale:** Minimal surface area makes adding new providers trivial. Async allows concurrent task execution for throughput. Token usage tracking is essential for the cost-accuracy frontier leaderboard dimension.

**Alternatives considered:**
- Synchronous-only (limits benchmark throughput on large runs)
- LangChain/LiteLLM wrapper (unnecessary dependency, hides provider-specific behavior)

### D7: Ingest pipeline — per-source scripts outputting Parquet, one DuckDB builder

**Decision:** Separate ingest scripts per data source (`nport_ingest.py`, `ncen_ingest.py`, etc.) each download and convert to Parquet. A final `build_duckdb.py` script reads all Parquet files and creates the `fundbench.duckdb` database with all views. `seed_database.sh` orchestrates the full pipeline.

**Rationale:** Parquet as intermediate format enables incremental updates (re-ingest one source without rebuilding everything). Separate scripts allow parallel development and independent testing. DuckDB reads Parquet natively, making the final assembly trivial.

**Alternatives considered:**
- Direct download to DuckDB (no intermediate, but harder to debug and no incremental updates)
- Single monolithic ingest script (harder to maintain and test)

### D8: Anti-contamination — parameterized tasks with quarterly rotation

**Decision:** Task YAML files use `${PARAM}` placeholders resolved from `task_params`. A rotation script generates new `task_params` each quarter using different fund series IDs and reporting periods. Gold answers are recomputed per rotation. Public gold answers are SHA-256 hashed; full values require the evaluation harness.

**Rationale:** Parameterization prevents models from memorizing specific numeric answers. Post-2024 data ensures information is after most training cutoffs. Quarterly rotation keeps the benchmark fresh.

**Alternatives considered:**
- Static tasks only (vulnerable to memorization over time)
- Fully synthetic data (loses real-world provenance, the core differentiator)

### D9: Leaderboard output — JSON results file with 6 dimensions

**Decision:** Each benchmark run produces a JSON file with: overall weighted score, time horizon (HCAST-style 50% completion interpolation), numerical accuracy (RMSE in bps), domain breakdown (6 sub-scores), tier progression (T1/T2/T3 pass rates), and per-task token usage for cost-accuracy frontier. No database or web service — just files.

**Rationale:** File-based output is portable, diff-able, and requires zero infrastructure. Researchers can build their own visualization. The 6 dimensions are defined in the spec and provide richer signal than a single score.

**Alternatives considered:**
- SQLite leaderboard database (adds complexity, researchers want raw data anyway)
- Only overall score (loses diagnostic value across domains and tiers)

## Risks / Trade-offs

**[SEC rate limiting]** → SEC EDGAR has a 10 req/sec limit with mandatory User-Agent header. Mitigation: ingest scripts use polite delays, retry with exponential backoff, and cache downloaded files. Full ingest runs once per quarter, not per benchmark run.

**[Data volume ~4GB]** → DuckDB file is large for Git. Mitigation: `data/` directory is gitignored. Provide `seed_database.sh` for reproducible setup. Optionally host pre-built DuckDB on MotherDuck for team sharing.

**[LLM-as-judge non-determinism]** → Qualitative rubric items scored by LLM may vary between runs. Mitigation: use temperature=0, structured prompts with explicit rubric criteria, and log judge reasoning. Only 8 of 50 tasks use LLM-as-judge for any rubric items. Report judge agreement rate.

**[OpenFIGI rate limits]** → Free tier allows 25 req/min. Mitigation: batch requests, cache responses in `security_master.parquet`, only call during ingest (not at benchmark runtime).

**[Token budget gaming]** → Agents could produce verbose output to consume budget without useful work. Mitigation: token budget is human_time_minutes × 500 tokens/min. Tasks exceeding budget score as failures. Budget is per-task, not pooled.

**[Quarterly rotation logistics]** → Recomputing gold answers each quarter requires domain expert validation. Mitigation: automate gold computation where possible (Tier 1 tasks are fully auto-gradeable). Flag Tier 3 tasks for human review on rotation.

## Open Questions

- **Pre-built DuckDB hosting**: Should we host a quarterly pre-built DuckDB snapshot on MotherDuck or a public S3 bucket for researchers who don't want to run ingest? (Deferred to Phase 2)
- **Private test set mechanism**: The spec calls for 20 private tasks (40%). How are these distributed and evaluated — secure API, or honor system with hashed gold answers? (Deferred to Phase 3)
- **CI integration**: Should we provide GitHub Actions workflows for automated benchmark runs on model release? (Nice-to-have, not blocking)
