<div align="center">

# FundBench

### Gold-standard AI benchmark for investment management & fund accounting

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-green.svg)](LICENSE)
[![Tests: 118 passing](https://img.shields.io/badge/tests-118%20passing-brightgreen.svg)]()
[![Tasks: 50](https://img.shields.io/badge/tasks-50-orange.svg)]()
[![GitHub stars](https://img.shields.io/github/stars/scalefirstai/FundBench?style=social)](https://github.com/scalefirstai/FundBench/stargazers)
[![GitHub issues](https://img.shields.io/github/issues/scalefirstai/FundBench)](https://github.com/scalefirstai/FundBench/issues)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/scalefirstai/FundBench/pulls)

</div>

---

## Why FundBench?

AI is transforming finance, but **no public benchmark covers the operational core** of investment management: fund accounting, reconciliation, corporate actions, trade operations, performance analytics, and regulatory reporting.

Existing benchmarks test general financial reasoning or simple Q&A. FundBench tests what fund operations professionals actually do — multi-step workflows on real SEC filings, with rubric-graded evaluation and human-calibrated difficulty.

**Key differentiators:**

- **Real data** — 120M+ position records from SEC EDGAR, not synthetic toy datasets
- **Operational scope** — 6 domains covering the full investment management lifecycle
- **Calibrated difficulty** — every task timed by domain experts (5 min to 8 hours)
- **Rigorous evaluation** — rubric-decomposed scoring with 7 grader types and partial credit
- **Anti-contamination** — post-2024 data, synthetic fund aliases, quarterly parameter rotation
- **Pluggable backends** — DuckDB (local), MotherDuck (cloud), PostgreSQL (enterprise)

---

## Benchmark at a Glance

| Metric | Value |
|--------|-------|
| **Total tasks** | 50 |
| **Domains** | 6 |
| **Difficulty tiers** | 3 (T1 / T2 / T3) |
| **Tests** | 118 |
| **Position records** | 120M+ |
| **Data sources** | 10 open-source feeds |
| **License** | Apache 2.0 |

---

## Task Domains

| Domain | Code | Tasks | Example Skills |
|--------|------|------:|----------------|
| **Fund Accounting** | `FA` | 10 | NAV verification, fee accrual, month-end close |
| **Reconciliation** | `REC` | 8 | Cash breaks, position matching, custodian reconciliation |
| **Corporate Actions** | `CA` | 8 | Dividend processing, stock splits, merger elections |
| **Operations** | `OPS` | 8 | Trade settlement, fail management, counterparty exposure |
| **Performance & Analytics** | `PERF` | 8 | Return attribution, risk decomposition, benchmark comparison |
| **Regulatory Reporting** | `REG` | 8 | N-PORT filing validation, compliance checks, audit trail |

---

## Difficulty Tiers

| Tier | Description | Human Time | Tasks | Example |
|------|-------------|------------|------:|---------|
| **T1** | Single computation or lookup | 5 – 20 min | 12 | NAV cross-verification (15 min) |
| **T2** | Multi-step workflow | 20 – 90 min | 25 | Fee accrual calculation (35 min) |
| **T3** | End-to-end operational task | 90 min – 8 hr | 9 | Month-end close (4 hr) |

Every task includes a `human_time_minutes` field calibrated by fund operations professionals.

---

## Quick Start

```bash
# Install
pip install fundbench

# Seed the local DuckDB with open-source data
python -m fundbench.ingest --all

# Run the benchmark against an agent
fundbench-run --agent claude --tier 1
```

<details>
<summary><strong>Optional extras</strong></summary>

```bash
# Install with agent SDKs
pip install "fundbench[agents]"

# Install with all backends
pip install "fundbench[backends]"

# Install everything (dev + agents + backends)
pip install "fundbench[all]"
```

</details>

---

## Architecture

```mermaid
flowchart LR
    subgraph Ingest
        EDGAR[SEC EDGAR]
        TREAS[Treasury]
        FED[Fed H.15]
        FIGI[OpenFIGI]
        FF[Fama-French]
    end

    subgraph Backend
        DDB[(DuckDB)]
        MD[(MotherDuck)]
        PG[(PostgreSQL)]
    end

    subgraph Harness
        TL[Task Loader]
        CI[Context Injector]
        PR[Prompt Renderer]
    end

    subgraph Agent
        CL[Claude]
        OA[OpenAI]
        CUSTOM[Custom]
    end

    subgraph Evaluator
        OP[Output Parser]
        RG[Rubric Grader]
        LJ[LLM Judge]
    end

    LB[Leaderboard]

    Ingest --> Backend
    Backend --> Harness
    Harness --> Agent
    Agent --> Evaluator
    Evaluator --> LB
```

**Modules:**

| Module | Path | Role |
|--------|------|------|
| **Ingest** | `ingest/` | Downloads SEC EDGAR, Treasury, Fed, FIGI, Fama-French → Parquet → DuckDB |
| **Backend** | `fundbench/data/` | Pluggable data access (DuckDB, MotherDuck, PostgreSQL) |
| **Harness** | `fundbench/harness/` | Task loading, data injection, prompt rendering, orchestration |
| **Agents** | `fundbench/agents/` | LLM adapters (Claude, OpenAI, custom) |
| **Evaluator** | `fundbench/harness/evaluator.py` | Rubric-decomposed auto-grading + LLM judge |
| **Leaderboard** | `fundbench/harness/leaderboard.py` | Multi-dimensional scoring and ranking |

---

## Evaluation

FundBench uses **rubric-decomposed scoring** — each task's 10-point score is split into independently graded rubric items with partial credit.

### Grader Types

| Grader | Use Case | Example |
|--------|----------|---------|
| `exact_match` | CUSIPs, LEIs, boolean flags | CUSIP lookup |
| `tolerance_abs` | Dollar amounts, NAV per share | `\|result - gold\| ≤ $100` |
| `tolerance_rel` | Ratios, percentages, basis points | `\|result - gold\| ≤ 1 bp` |
| `table_aggregate` | Accrual schedules, allocation tables | Row count + SUM tolerance |
| `set_precision_recall` | Identified breaks, flagged items | Precision/recall scoring |
| `llm_as_judge` | Qualitative analysis, decision memos | Claude/GPT-4o with rubric |
| `human_review` | Complex judgment, edge cases | Expert review |

---

## Leaderboard

FundBench ranks agents across **6 dimensions** — not just accuracy:

1. **Overall Score** — weighted mean across all 50 tasks
2. **Time Horizon** — 50%-completion time (adapted from HCAST framework)
3. **Numerical Accuracy** — tolerance-graded precision on quantitative answers
4. **Domain Breakdown** — per-domain scores across all 6 operational areas
5. **Tier Progression** — performance degradation from T1 → T2 → T3
6. **Cost–Accuracy Frontier** — Pareto efficiency of score vs. API spend

---

## Data Sources

All data is **open-source and freely available** (no paid terminals required):

| Source | Data | Coverage |
|--------|------|----------|
| [SEC EDGAR N-PORT](https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&type=N-PORT) | Fund holdings, NAV, risk metrics | 2022–2024, ~120M positions |
| [SEC EDGAR N-CEN](https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&type=N-CEN) | Fund structure, custodians, fees | Annual filings |
| [SEC EDGAR XBRL](https://efts.sec.gov/LATEST/search-index) | Financial statements (10-K/10-Q) | Standardized filings |
| [SEC 13F Holdings](https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&type=13F) | Institutional holdings | Quarterly |
| [SEC N-PX](https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&type=N-PX) | Proxy voting records | Annual |
| [Treasury Fiscal Data](https://fiscaldata.treasury.gov/) | Daily par yield curves (1M–30Y) | Daily |
| [Federal Reserve H.15](https://www.federalreserve.gov/releases/h15/) | Fed funds, SOFR, prime, T-bill, swaps | Daily/weekly |
| [OpenFIGI](https://www.openfigi.com/) | CUSIP/ISIN/FIGI/SEDOL cross-reference | Free tier (25 req/min) |
| [Fama-French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) | Market/SMB/HML research factors | Monthly |
| [EDGAR Full-Text](https://efts.sec.gov/LATEST/search-index) | 8-K corporate actions search | Full text |

---

## Anti-Contamination

FundBench is designed to resist data leakage and memorization:

- **Post-2024 filing dates** — task parameters use recent data outside typical training windows
- **Synthetic fund aliases** — real funds are aliased (e.g., "PacificRidge Large Cap Equity Fund") to prevent name-based lookup
- **Quarterly parameter rotation** — `TASK_SERIES_ID` and `TASK_PERIOD` rotate each quarter so cached answers go stale
- **4-stage validation** — schema check → gold-answer regression → cross-task consistency → contamination scan

---

## Contributing

We welcome contributions! Here's how to get started:

### Adding a new task

1. Create a YAML file in `tasks/<tier>/` following the existing task YAML format
2. Add gold answers in `gold_answers/`
3. Run validation: `fundbench-validate tasks/<domain>/your-task.yaml`

### Adding an agent adapter

1. Subclass `BaseAgent` in `fundbench/agents/`
2. Implement `solve(task_prompt, data_context) -> str`
3. Register in `fundbench/agents/registry.py`

### Running tests

```bash
pip install "fundbench[dev]"
pytest tests/
```

### Code style

```bash
ruff check .
ruff format .
```

---

## Citation

If you use FundBench in your research, please cite:

```bibtex
@software{fundbench2025,
  title     = {FundBench: A Gold-Standard AI Benchmark for Investment Management},
  author    = {FundBench Contributors},
  year      = {2025},
  url       = {https://github.com/scalefirstai/FundBench},
  license   = {Apache-2.0}
}
```

---

## License

FundBench is released under the [Apache License 2.0](LICENSE).

```
Copyright 2026 FundBench Contributors

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0
```
