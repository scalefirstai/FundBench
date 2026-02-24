# FundBench — Gold Standard AI Benchmark for Investment Management & Fund Accounting

**Technical Specification v1.0 | February 2026**

> 50 Real-World Skills · Open-Source Data · DuckDB-Powered · 6 Domains · 3 Tiers

---

## Table of Contents

1. [Purpose & Design Philosophy](#1-purpose--design-philosophy)
2. [Open-Source Data Sources](#2-open-source-data-sources)
3. [Data Architecture & Backend Design](#3-data-architecture--backend-design)
4. [Task Taxonomy — 50 Skills](#4-task-taxonomy--50-skills)
5. [Task File Format Specification](#5-task-file-format-specification)
6. [Evaluation Framework](#6-evaluation-framework)
7. [Implementation Roadmap](#7-implementation-roadmap)
8. [Benchmark Integrity & Governance](#8-benchmark-integrity--governance)
9. [Relationship to Prior Work](#9-relationship-to-prior-work)
- [Appendix A: All 50 Tasks Summary](#appendix-a-all-50-tasks-summary)
- [Appendix B: Data Access Reference](#appendix-b-data-access-reference)

---

## 1. Purpose & Design Philosophy

FundBench is a rigorous, open-source evaluation framework for measuring AI agent capability on the real operational tasks performed daily by investment management and fund accounting professionals. It is modelled on the SWE-bench / HCAST paradigm — tasks derived from real-world data, objectively verifiable outcomes, and difficulty calibrated against actual human expert time-to-completion.

> **Why this exists:** No existing benchmark (FinBen, FinanceBench, InvestorBench, Finance Agent Benchmark) covers fund operations. They test public equity research, sentiment analysis, or trading signals — not NAV calculation, reconciliation, corporate action processing, or regulatory reporting. FundBench fills that gap.

### 1.1 Core Design Principles

| Principle | Description |
|---|---|
| **Real-World Provenance** | Every task is grounded in actual SEC regulatory filings. Data comes from N-PORT, N-CEN, XBRL, 13F filings — the same documents fund accountants and investment operations teams work with daily. |
| **Objective Verifiability** | Every task has a deterministic gold answer with defined numerical tolerances. No subjective scoring. Partial credit is awarded per sub-step using decomposed rubrics. |
| **Human-Calibrated Difficulty** | Before inclusion, each task is completed by a domain expert (CFA/CAIA-level) and timed. Human completion time determines the task's tier and its contribution to the FundBench time-horizon metric. |
| **Pluggable Data Backend** | Tasks declare logical data requirements. The harness resolves these against DuckDB (local), MotherDuck (cloud), or Postgres (enterprise) via a single env-var switch. No task YAML changes when switching backends. |
| **Anti-Contamination** | All tasks use post-2024 SEC filings (after most LLM training cutoffs). Synthetic fund aliases and anonymized identifiers prevent training data leakage. Dataset rotates quarterly. |
| **Agentic, Not QA** | Tasks require multi-step reasoning, tool use, and error recovery — not single-shot lookups. Agents must identify relevant data, perform calculations, validate results, and produce structured outputs. |

---

## 2. Open-Source Data Sources

All data used in FundBench is freely available from public government and regulatory sources. No proprietary data, vendor data, or institutional data is used. The full dataset can be reproduced by any researcher running the provided ingest scripts.

### 2.1 Primary Data Sources

| Source | Filing Type | Frequency | Key Fields | Primary Skills Covered |
|---|---|---|---|---|
| **SEC EDGAR N-PORT** | NPORT-P / NPORT-P/A | Monthly filed, Quarterly public | Holdings, NAV, returns, risk metrics (DV01, spread duration), liquidity classification, Level 1/2/3 | NAV calc, holdings analysis, risk metrics, liquidity |
| **SEC EDGAR N-CEN** | N-CEN / N-CEN/A | Annual | Fund type, custodian, transfer agent, adviser, AUM 12-month, fee structures, swing pricing | Fund structure, service provider relationships, fee modeling |
| **SEC EDGAR XBRL** | 10-K / 10-Q XBRL | Quarterly/Annual | Standardized financial statements: income, balance sheet, cash flows, notes (EPS, segments, derivatives) | P&L attribution, financial statement analysis, audit checks |
| **SEC 13F Holdings** | 13F-HR | Quarterly | Institutional holdings >$100M AUM: CUSIP, shares, market value, put/call, investment discretion | Portfolio composition, concentration analysis, peer comparison |
| **SEC N-PX** | N-PX | Annual | Proxy voting records: issuer, meeting date, proposal, vote cast, shares voted | Corporate governance, voting policy compliance |
| **Treasury Fiscal Data** | Yield curves / rates | Daily | Daily par yield curves (1M–30Y), OFR financial stress index | Fixed income pricing, duration, DV01, accruals |
| **Federal Reserve H.15** | Selected interest rates | Daily/Weekly | Fed funds, SOFR, prime rate, T-bill, swap rates, corporate spreads | Floating rate accruals, swap valuations, risk-free rate tasks |
| **OpenFIGI API** | Security master | Real-time | CUSIP → FIGI → ISIN → ticker mapping, asset class, security type, exchange, currency | Instrument identification, cross-reference, corporate actions |
| **Fama-French Factors** | Research factors | Monthly | Market, SMB, HML factors (Ken French data library) | Factor decomposition, performance attribution |
| **EDGAR Full-Text (EFTS)** | All filings | Continuous | Full-text search across all SEC filings | Corporate action research, disclosure analysis |

> **Data volumes:** N-PORT covers ~10,000+ funds filing monthly. 2022–2024 data (12 quarters public) yields ~120M+ position-level records and ~30M fund-level records — sufficient for robust benchmark task construction with real statistical variation.

### 2.2 N-PORT Schema — Key Tables

The N-PORT structured dataset (available from SEC DERA) contains several logical tables that form the backbone of FundBench tasks:

| Table Name | Key Columns | Used In Tasks |
|---|---|---|
| `FUND_REPORTED_INFO` | `total_assets`, `net_assets`, `net_asset_val`, `monthly_total_return_1/2/3`, `net_realize_gain_nonderiv_mon1-3`, `borrowing_pay_within_1yr`, `series_id`, `period_of_report` | NAV verification, performance calc, leverage analysis, cash flow |
| `INVESTMENT_OR_SECURITY` | `name`, `lei`, `cusip`, `isin`, `balance`, `units`, `currency_cd`, `exchange_rate`, `value_usd`, `pct_val_fund`, `payoff_profile`, `asset_cat`, `issuer_cat`, `inv_country`, `fair_val_level`, `is_restricted_sec` | Holdings analysis, concentration, liquidity, Level 3 flagging, diversification |
| `INTEREST_RATE_RISK` | `intrst_rate_risk_id`, `currency_cd`, `dv01`, `dvbp`, `intrst_rate_change` (various scenarios) | Duration risk, DV01 computation, stress testing, fixed income attribution |
| `BORROWER` | `borrower_id`, `name`, `lei`, `aggr_val_coll`, `aggr_val_coll_pct` | Securities lending, collateral management, counterparty exposure |
| `EXPLANATORY_NOTE` | `item_no`, `explanation` | Qualitative reasoning tasks, exception identification, disclosure analysis |

---

## 3. Data Architecture & Backend Design

### 3.1 Pluggable Backend Pattern

FundBench uses a strategy-pattern data layer. Every task specifies logical data requirements; the harness resolves them to whichever physical backend is configured via environment variable.

```
SEC EDGAR        Ingest          Parquet         DuckDB /        Task            Evaluation
Public Data  →   Pipeline   →   Store      →    MotherDuck  →   Harness    →    & Score
N-PORT           Python ETL      Partitioned      Pluggable       YAML tasks      Rubric
N-CEN            Quarterly       year/quarter     SQL backend     + agent         grader +
XBRL             refresh                                          runner          leaderboard
13F
```

| Backend | Use Case | Setup | Scale | Switch Command |
|---|---|---|---|---|
| **DuckDB (local .db file)** | Individual researcher, CI/CD | Zero — embedded in Python | Millions of rows, sub-second queries | `FUNDBENCH_BACKEND=duckdb` |
| **DuckDB (in-memory)** | Unit tests, fast iteration | Zero | Subset of data loaded per task | `FUNDBENCH_BACKEND=duckdb_mem` |
| **MotherDuck (cloud)** | Team sharing, canonical dataset | `MOTHERDUCK_TOKEN` env var | Full SEC dataset, auto-sync | `FUNDBENCH_BACKEND=motherduck` |
| **Postgres** | Production validation, CI pipelines | `DATABASE_URL` env var | Unlimited, managed | `FUNDBENCH_BACKEND=postgres` |
| **Bolt (SQLite-compatible)** | Edge deployment, offline | File path | Single-node analytical | `FUNDBENCH_BACKEND=bolt` |

### 3.2 Logical Schema (Backend-Agnostic)

All tasks query these views, which are materialized differently per backend but present identical column names and types:

```sql
-- Core views available to all tasks

-- From N-PORT: Fund-level monthly data
fund_reported_info (
    accession_no, period_of_report, series_id, series_name,
    total_assets, net_assets, net_asset_val,
    monthly_total_return_1, monthly_total_return_2, monthly_total_return_3,
    net_realize_gain_nonderiv_mon1, net_realize_gain_nonderiv_mon2, net_realize_gain_nonderiv_mon3,
    borrowing_pay_within_1yr
)

-- From N-PORT: Position-level holdings
investment_or_security (
    accession_no, holding_id,
    name, lei, cusip, isin, balance, units,
    currency_cd, exchange_rate, value_usd,
    pct_val_fund, payoff_profile, asset_cat,
    issuer_cat, inv_country, fair_val_level, is_restricted_sec
)

-- From N-PORT: Duration/DV01 per fund
interest_rate_risk (
    accession_no, currency_cd, dv01, dvbp,
    pct_change_3mo_up, pct_change_3mo_down,
    pct_change_1yr_up, pct_change_1yr_down,
    pct_change_5yr_up, pct_change_5yr_down,
    pct_change_10yr_up, pct_change_10yr_down,
    pct_change_30yr_up, pct_change_30yr_down
)

-- From N-CEN: Annual fund structure
fund_structure (
    cik, series_id, registrant_name, series_name,
    fiscal_year_end, fund_type,
    is_master_fund, is_feeder_fund,
    custodian_name, transfer_agent_name, investment_adviser_name,
    total_net_assets_mon1 .. total_net_assets_mon12,
    has_swing_pricing, has_liquidity_fee
)

-- Reference: Security master (OpenFIGI + EDGAR)
security_master (
    cusip, isin, figi, sedol,
    name, issuer, asset_class, sector,
    country_of_risk, currency, exchange
)

-- Reference: Daily Treasury par yield curves
yield_curves (
    date,
    maturity_1mo, maturity_3mo, maturity_6mo,
    maturity_1yr, maturity_2yr, maturity_5yr,
    maturity_10yr, maturity_30yr
)

-- Reference: Fed H.15 interest rates
fx_rates (
    date, currency_pair, spot_rate, source
)
```

### 3.3 Task Data Injection Protocol

The harness resolves a task's `data_requirements` at runtime and injects materialized data into the agent prompt as structured JSON tables. The agent never queries the database directly — it receives data and is evaluated on analytical reasoning over that data. This prevents backend-specific SQL leakage into task solutions.

```yaml
# How data_requirements maps to agent context:

data_requirements:
  - view: fund_reported_info
    filter:
      series_id: 'S000002848'
      period_of_report: '2024-09-30'
    columns: [series_name, total_assets, net_assets, net_asset_val,
              monthly_total_return_1, monthly_total_return_2, monthly_total_return_3]

  - view: investment_or_security
    filter:
      join: fund_reported_info.accession_no   # resolved at runtime
    columns: [name, cusip, value_usd, pct_val_fund, fair_val_level, asset_cat]
    limit: 500

# → Agent receives:
# {fund_reported_info}: [{series_name: "Vanguard 500 Index...", total_assets: 532e9, ...}]
# {investment_or_security}: [{name: "Apple Inc", cusip: "037833100", value_usd: 18.4e9, ...}]
```

---

## 4. Task Taxonomy — 50 Skills

The 50 skills are organized across 6 domains and 3 difficulty tiers. Tier classification is determined by human expert completion time, measured empirically before task inclusion.

### Tier Structure

| Tier | Definition | Human Time | # Tasks | AI Baseline (SOTA) | Horizon |
|---|---|---|---|---|---|
| **Tier 1 — Point** | Single computation or lookup with deterministic answer | 5–20 min | 15 | ~70–85% | Low (baseline) |
| **Tier 2 — Workflow** | Multi-step analysis requiring sequential reasoning and self-validation | 20–90 min | 25 | ~30–50% | Medium (frontier) |
| **Tier 3 — Long-Horizon** | End-to-end operational task requiring judgment and multi-tool use | 90–480 min | 10 | ~5–20% | High (aspirational) |

---

### Domain A — Fund Accounting Core (10 Skills)

**Data sources:** N-PORT (`fund_reported_info`, `investment_or_security`) + N-CEN (`fund_structure`) + Treasury yield curves for accrual calculations.

---

#### `FA-01` NAV Cross-Verification from N-PORT Filing
**Tier:** 1 · **Human time:** ~15 min · **Data:** N-PORT: fund_reported_info + investment_or_security

Sum all position `value_usd` fields and cross-check against the fund's reported `net_assets`. Identify and explain any delta exceeding tolerance. Compute percentage deviation and classify root cause (rounding, excluded positions, accruals not in holdings).

**Gold answer:** Sum of position `value_usd` ≈ reported `net_assets` within 0.01%. Discrepancy identified and classified. Expected: < $50K delta for large-cap equity funds.

**Rubric:** (2pts) Correct position summation · (3pts) Accurate delta computation · (3pts) Delta classification · (2pts) Correct tolerance assessment

---

#### `FA-02` Share Class NAV Allocation
**Tier:** 1 · **Human time:** ~20 min · **Data:** N-PORT + N-CEN share class data

Allocate fund-level NAV to each share class using reported series/class data from N-PORT and N-CEN. Compute NAV per share for each class. Verify that per-class NAV allocations sum back to fund-level NAV.

**Gold answer:** NAV per share per class with tolerance ±$0.001. Class allocations sum to fund total.

**Rubric:** (3pts) Correct pro-rata allocation · (4pts) NAV/share per class within tolerance · (3pts) Cross-check sums correctly

---

#### `FA-03` Expense Ratio Back-Calculation
**Tier:** 1 · **Human time:** ~18 min · **Data:** N-PORT (monthly returns) + N-CEN (reported expense ratios)

Derive the implied gross expense ratio from three months of gross vs. net return differentials in N-PORT. Compare to the N-CEN reported annual expense ratio. Flag if discrepancy exceeds 5bp.

**Gold answer:** Implied gross expense ratio within ±5bp of N-CEN reported figure. Any discrepancy classified (timing, share-class difference, reporting lag).

**Rubric:** (4pts) Correct gross return derivation · (3pts) Annualization · (3pts) Comparison and flag logic

---

#### `FA-04` Management Fee Accrual Calculation
**Tier:** 2 · **Human time:** ~35 min · **Data:** N-PORT AUM time-series + N-CEN adviser fee schedule

Calculate daily management fee accrual for a 30-day period given the fund's AUM time-series and tiered fee schedule from N-CEN disclosures. Output a daily accrual schedule and month-end total. Handle partial first/last day and tiered breakpoints correctly.

**Gold answer:** 31-row daily accrual schedule. Month-end total within ±$100 on amounts > $1M. Tiered breakpoints applied correctly. Partial day handling demonstrably correct.

**Rubric:** (2pts) Daily AUM correctly derived · (3pts) Tiered breakpoints applied · (3pts) Monthly total within $100 · (2pts) Partial day handling

---

#### `FA-05` Performance Fee High-Water Mark Reset
**Tier:** 2 · **Human time:** ~45 min · **Data:** N-PORT (monthly returns time-series) + N-CEN (performance fee terms)

Determine whether a performance fee is payable given a 12-month return series, hurdle rate, and high-water mark history from N-CEN disclosures. Calculate the exact fee amount. Handle partial period allocation correctly when performance crosses hurdle mid-period.

**Gold answer:** Boolean fee-payable flag (correct). Fee amount within ±$500. Correct HWM reset date identified. Partial period allocation demonstrably correct.

**Rubric:** (2pts) HWM correctly identified · (2pts) Hurdle comparison correct · (3pts) Fee amount within tolerance · (3pts) Partial period allocation

---

#### `FA-06` Income Distribution Calculation
**Tier:** 2 · **Human time:** ~40 min · **Data:** N-PORT (income fields) + N-CEN (distribution policy)

Compute distributable income per share for a fixed income fund: separate interest income, dividend income, short-term vs. long-term capital gains, and foreign source income. Output must be consistent with N-PORT reported distributions within tolerance.

**Gold answer:** Income by type per share within ±0.001¢. Classification between income types correct. Total distributable income matches N-PORT reported figure within ±0.01%.

**Rubric:** (3pts) Income type classification · (4pts) Per-share computation · (3pts) Consistency with N-PORT reported figure

---

#### `FA-07` Master-Feeder Allocation Audit
**Tier:** 2 · **Human time:** ~60 min · **Data:** N-PORT (master + feeder fund filings) + N-CEN (feeder identification)

Given a master fund N-PORT and two feeder fund N-PORTs, verify that feeder allocations of income, expenses, and unrealized gains sum correctly to master totals. Identify the feeder funds via N-CEN relationships. Flag any allocation error exceeding 1bp.

**Gold answer:** All allocation errors identified (known set of 0–3 injected breaks). Each error quantified in dollars and basis points. Correct feeder identification via N-CEN.

**Rubric:** (3pts) Correct feeder identification · (4pts) Income/expense allocation verification · (3pts) Error identification and quantification

---

#### `FA-08` Side Pocket Valuation Impact
**Tier:** 3 · **Human time:** ~120 min · **Data:** N-PORT (restricted securities + `fair_val_level`) + N-CEN disclosures

Identify all Level 3 and restricted securities in a fund's N-PORT. Model the NAV impact of a 20% haircut scenario on all Level 3 assets. Compute revised NAV per share, impact as basis points of total NAV, and flag if revised Level 3 percentage crosses the 15% regulatory threshold.

**Gold answer:** Complete inventory of Level 3 and restricted holdings. Haircut NAV per share within ±$0.01. Basis point impact within ±1bp. Regulatory threshold assessment correct.

**Rubric:** (3pts) Complete Level 3 inventory · (3pts) Haircut NAV computation · (2pts) Basis point impact · (2pts) Regulatory threshold assessment

---

#### `FA-09` Equalisation Reserve Accounting
**Tier:** 3 · **Human time:** ~150 min · **Data:** N-PORT (share class flows + returns) + N-CEN (equalisation terms)

Model the equalisation mechanism for subscriptions and redemptions during a performance period using N-PORT share movement data. Compute per-class equalisation credits and debits. Verify that the mechanism correctly prevents dilution of existing investors' accrued performance.

**Gold answer:** Per-class equalisation credits/debits table. Anti-dilution verification correct. Total equalisation reserve consistent with N-PORT reported figures.

**Rubric:** (4pts) Correct equalisation mechanism · (3pts) Per-class computation · (3pts) Anti-dilution verification

---

#### `FA-10` Month-End Close Checklist Completion
**Tier:** 3 · **Human time:** ~240 min · **Data:** Full N-PORT filing + N-CEN + XBRL (10-K notes)

Execute a full month-end close for a fund family: verify NAV, calculate accruals, reconcile income, flag Level 3 movements, check fee calculations, validate distribution, and produce a structured exception report. Each checklist item must have evidence cited from source data.

**Gold answer:** Structured JSON close checklist with pass/fail per item. All known exceptions correctly identified. Evidence citations reference correct N-PORT fields. Exception report actionable and complete.

**Rubric:** (2pts) NAV verification · (2pts) Accrual checks · (2pts) Income reconciliation · (2pts) Fee validation · (2pts) Exception report quality

---

### Domain B — Reconciliation & Break Management (8 Skills)

**Data sources:** N-PORT position data cross-referenced against synthetic custodian files seeded from actual N-PORT values with programmatically introduced breaks. Breaks are deterministic and reproducible.

---

#### `REC-01` Position Reconciliation Break Identification
**Tier:** 1 · **Human time:** ~15 min · **Data:** N-PORT holdings + synthetic custodian file (derived from N-PORT with 3 introduced breaks)

Given an N-PORT position file and a custodian position file for the same fund and date — with exactly 3 breaks introduced — identify all discrepancies. Classify each by break type: quantity difference, price difference, currency mismatch, or missing position. Quantify market value impact per break.

**Gold answer:** All 3 breaks identified (precision = 1.0, recall = 1.0). Each classified correctly by type. Market value impact per break within ±$1,000.

**Rubric:** (4pts) Break identification (all 3) · (3pts) Classification accuracy · (3pts) Market value impact

---

#### `REC-02` Cash Reconciliation with FX Breaks
**Tier:** 1 · **Human time:** ~20 min · **Data:** N-PORT (currency_cd, exchange_rate) + synthetic cash ledger

Reconcile multi-currency cash positions between N-PORT reported values and a synthetic accounting ledger. Identify FX conversion breaks where the exchange rate used differs by more than 0.1% from the N-PORT reported rate. Output a break report with FX-adjusted amounts in base currency.

**Gold answer:** All FX breaks identified. FX-adjusted amounts within ±0.1% of gold. Currency of each break correctly identified.

**Rubric:** (3pts) Break identification · (4pts) FX-adjusted amounts · (3pts) Currency classification

---

#### `REC-03` Pricing Discrepancy Analysis
**Tier:** 2 · **Human time:** ~30 min · **Data:** N-PORT (value_usd, balance) + derived implied prices vs. reference prices

Derive the implied price per unit (`value_usd / balance`) for each holding. Compare against reference prices. Flag all positions where implied price deviates more than 25bp from reference. Classify each flagged position as: stale price, pricing source difference, FX issue, or corporate action effect.

**Gold answer:** All positions with deviation > 25bp identified. Classification correct for ≥90% of flagged positions. Deviation magnitude computed within ±1bp.

**Rubric:** (3pts) Complete identification of deviations · (4pts) Classification accuracy · (3pts) Quantification of deviations

---

#### `REC-04` Corporate Action Break Resolution
**Tier:** 2 · **Human time:** ~45 min · **Data:** N-PORT (holdings pre/post + CUSIP changes) + OpenFIGI security master

Identify holdings that changed CUSIP between two consecutive N-PORT filing dates. Cross-reference OpenFIGI to confirm the corporate event type (merger, acquisition, restructuring, or name change only). Compute expected post-event position based on event terms. Compare to N-PORT reported position and quantify any residual break.

**Gold answer:** All CUSIP changes identified. Event type classified correctly. Expected post-event position within ±1 unit. Residual break (if any) quantified in dollars.

**Rubric:** (3pts) CUSIP change identification · (3pts) Event classification via OpenFIGI · (4pts) Post-event position and break quantification

---

#### `REC-05` Multi-Custodian Position Aggregation
**Tier:** 2 · **Human time:** ~50 min · **Data:** N-PORT (multi-custodian fund via N-CEN) + synthetic per-custodian files

Aggregate positions across two custodians for a fund with a split-custody arrangement. Handle duplicate CUSIP positions held at both custodians (long at one, short at another — net to zero). Produce a consolidated net position file and a break report comparing consolidated positions to N-PORT reported figures.

**Gold answer:** Consolidated position file with correct netting. Break report complete. Net position for each CUSIP within ±1 unit of N-PORT reported figure.

**Rubric:** (3pts) Correct netting of duplicate CUSIPs · (4pts) Consolidated position accuracy · (3pts) Break report completeness

---

#### `REC-06` Aged Break Investigation Protocol
**Tier:** 2 · **Human time:** ~60 min · **Data:** N-PORT time-series (3 consecutive quarters) + synthetic break history

Analyze three consecutive quarters of N-PORT filings to identify positions with consistent discrepancies (candidate for systematic break classification). Categorize by aging bucket: 0–30, 30–60, 60–90, 90+ days. For each aged break, recommend a resolution pathway: auto-clear, escalate to custodian, or write-off.

**Gold answer:** All systematic breaks identified (consistent across ≥2 quarters). Aging buckets correctly assigned. Resolution recommendations consistent with break type and age.

**Rubric:** (4pts) Systematic break identification · (3pts) Aging bucket classification · (3pts) Resolution recommendation quality

---

#### `REC-07` IBOR vs. ABOR Reconciliation
**Tier:** 3 · **Human time:** ~120 min · **Data:** N-PORT (ABOR view) + synthetic IBOR-sourced positions with T+0 vs T+2 timing differences

Reconcile Investment Book of Record (T+0, trade-date basis) positions against Accounting Book of Record (T+2, settlement-date basis) for a fund with active pending settlements. Identify all timing differences. Compute cash and position impact of unsettled trades. Distinguish legitimate unsettled positions from actual breaks.

**Gold answer:** All timing differences identified and correctly classified (timing vs. break). Cash impact for each unsettled trade within ±$100. Final IBOR/ABOR position delta table complete and accurate.

**Rubric:** (3pts) Timing vs. break classification · (4pts) Cash impact computation · (3pts) Complete reconciliation table

---

#### `REC-08` OTC Derivatives Tri-Party Reconciliation
**Tier:** 3 · **Human time:** ~180 min · **Data:** N-PORT (OTC derivative positions, payoff_profile=swap/option) + synthetic trade capture + counterparty confirms

Reconcile OTC swap positions across three systems: N-PORT reported values, internal trade capture valuations, and counterparty confirmations. Compute MTM differences between each pair. Identify hedge accounting breaks. Classify breaks by instrument type. Produce a structured break report.

**Gold answer:** All MTM differences correctly computed per system pair. Hedge accounting breaks identified (known set). Break report structured by instrument type. Total unreconciled exposure quantified in dollars.

**Rubric:** (3pts) MTM difference computation · (3pts) Hedge accounting break identification · (4pts) Structured break report quality

---

### Domain C — Corporate Actions (8 Skills)

**Data sources:** N-PORT consecutive filing comparisons (detecting position changes) + OpenFIGI API (for CUSIP/ISIN event mapping) + SEC EDGAR 8-K filings (for corporate action announcements and terms).

---

#### `CA-01` Stock Split Position Adjustment
**Tier:** 1 · **Human time:** ~12 min · **Data:** N-PORT pre/post split + OpenFIGI + 8-K announcement

Given a pre-split N-PORT position and a 2:1 split announcement from the company's 8-K filing, compute the expected post-split position (shares doubled, price halved). Verify against the next N-PORT filing. Compute any rounding differences and their NAV impact.

**Gold answer:** Post-split shares correct (within ±1 share due to rounding). Implied post-split price within ±$0.01. NAV impact of rounding differences computed correctly.

**Rubric:** (4pts) Post-split position accuracy · (3pts) Price adjustment · (3pts) Rounding difference and NAV impact

---

#### `CA-02` Cash Dividend Accrual and Receipt
**Tier:** 1 · **Human time:** ~18 min · **Data:** N-PORT (income fields + holdings) + Treasury fiscal data (ex-dividend dates)

Calculate expected dividend receivable for an equity fund given ex-dividend dates and declared amounts for each holding. Verify that N-PORT reported dividend income is consistent with holdings and announced dividend rates. Flag any missing or excess accruals exceeding $1,000.

**Gold answer:** Expected dividend receivable within ±$10. All discrepancies vs. N-PORT reported income identified and quantified. Missing/excess accruals correctly flagged.

**Rubric:** (4pts) Dividend receivable computation · (3pts) N-PORT consistency check · (3pts) Discrepancy identification

---

#### `CA-03` Rights Issue Entitlement and Subscription
**Tier:** 2 · **Human time:** ~40 min · **Data:** N-PORT (pre-rights holdings) + 8-K (rights terms: ratio, subscription price, expiry)

Compute the rights entitlement for a fund given its pre-event position and the rights ratio from the 8-K. Calculate maximum subscription cost, nil-paid rights value, and impact on fund NAV under three scenarios: (a) full subscription, (b) sell all rights, (c) partial exercise (50%). Verify that the post-event N-PORT is consistent with the chosen scenario.

**Gold answer:** Rights entitlement within ±1 right. All three scenario NAV impacts within ±$1,000. Post-event N-PORT consistency verified correctly.

**Rubric:** (3pts) Entitlement computation · (4pts) Three-scenario analysis · (3pts) Post-event N-PORT consistency

---

#### `CA-04` Merger & Acquisition Cash-Out Processing
**Tier:** 2 · **Human time:** ~50 min · **Data:** N-PORT (acquired company holdings) + 8-K M&A announcement + XBRL (acquiree financials)

Process the acquisition of a portfolio holding: compute realized gain/loss vs. acquisition cost basis (derived from N-PORT book value fields), calculate cash proceeds, update the position to zero, and verify the N-PORT reported gain matches expectation. Handle partial cash / partial stock consideration splits using the 8-K announced ratio.

**Gold answer:** Realized gain/loss within ±$100. Cash proceeds correctly computed. Post-acquisition position zero. N-PORT reported gain matches expectation within ±0.1%.

**Rubric:** (3pts) Realized gain/loss computation · (3pts) Cash/stock consideration split · (4pts) N-PORT consistency

---

#### `CA-05` Spin-Off Position and Cost Basis Allocation
**Tier:** 2 · **Human time:** ~55 min · **Data:** N-PORT (parent company holding) + 8-K (spin-off terms + cost basis allocation ratio)

Process a spin-off: allocate cost basis between the parent and the spun-off entity using the IRS-compliant fair value ratio disclosed in the 8-K. Compute new positions for both parent and SpinCo. Verify both positions against the post-event N-PORT. Confirm that allocated cost basis sums to original cost basis.

**Gold answer:** Parent and SpinCo positions within ±1 share. Cost basis allocation within ±0.1% of announced ratio. Sum of allocated basis equals original basis within ±$1.

**Rubric:** (3pts) Position computation for both entities · (4pts) Cost basis allocation accuracy · (3pts) Basis sum verification

---

#### `CA-06` Tender Offer Participation Decision
**Tier:** 2 · **Human time:** ~45 min · **Data:** N-PORT (target company holdings) + 8-K (tender offer terms) + 13F (fund manager stance)

Evaluate a tender offer for a fund holding: compute expected proceeds at the tender price, model a proration scenario (tender oversubscribed to 120%), calculate expected cash vs. remaining position under proration, and determine whether participating vs. holding is value-accretive given the N-PORT reported book value.

**Gold answer:** Expected proceeds without proration within ±$100. Pro-rated cash and remaining position correctly computed. Value-accretion analysis conclusion correct given N-PORT book value.

**Rubric:** (3pts) Tender proceeds computation · (4pts) Proration modeling · (3pts) Value-accretion analysis

---

#### `CA-07` Bond Maturity and Reinvestment Processing
**Tier:** 2 · **Human time:** ~35 min · **Data:** N-PORT (fixed income holdings + maturity dates) + Treasury yield curves

Identify all maturing bonds in a fixed income fund's N-PORT for the next 30-day period. Calculate principal receipt, final coupon accrual, and premium/discount amortization on the maturity date for each. Model two reinvestment scenarios: (a) roll into a new on-the-run Treasury of the same maturity bucket, (b) hold as cash. Compute yield impact of each scenario.

**Gold answer:** All maturing bonds identified. Final coupon and amortization amounts within ±$10 per bond. Yield impact of both scenarios within ±1bp.

**Rubric:** (3pts) Maturity identification · (4pts) Coupon and amortization computation · (3pts) Reinvestment scenario yields

---

#### `CA-08` Voluntary vs. Mandatory Action Classification and Processing
**Tier:** 3 · **Human time:** ~150 min · **Data:** N-PORT (full holdings) + 8-K corpus (multiple action types) + EDGAR full-text search

Given a set of 8-K filings for a fund's holdings during a calendar month, classify each announced corporate action as mandatory (no election required — auto-process) or voluntary (requires fund manager decision). For mandatory actions, generate the position adjustment. For voluntary actions, produce a decision memo with financial analysis of each election option.

**Gold answer:** Classification correct for ≥95% of actions. Mandatory actions correctly processed (position adjustments accurate within ±1 unit). Decision memos cover all required financial analysis elements for voluntary actions.

**Rubric:** (4pts) Mandatory/voluntary classification · (3pts) Mandatory action processing accuracy · (3pts) Decision memo quality for voluntary actions

---

### Domain D — Investment Operations & Trade Processing (8 Skills)

**Data sources:** N-PORT (position-level data with `payoff_profile`, `asset_cat` fields for instrument classification) + synthetic trade files seeded from N-PORT positions + interest rate risk tables for derivatives.

---

#### `OPS-01` Trade Lifecycle State Validation
**Tier:** 1 · **Human time:** ~15 min · **Data:** Synthetic trade file (seeded from N-PORT positions) + N-PORT settlement data

Given a trade file for 20 positions spanning all lifecycle states (new trade, partially settled, fully settled, failed), classify each trade by its current lifecycle state. Compute T+2 expected settlement amounts in base currency. Flag any trades past their expected settlement date.

**Gold answer:** All lifecycle states correctly classified. Settlement amounts within ±$100. All overdue trades flagged. Expected settlement dates correctly computed.

**Rubric:** (4pts) Lifecycle state classification · (3pts) Settlement amount computation · (3pts) Overdue flag accuracy

---

#### `OPS-02` FX Trade Processing and Base Currency Conversion
**Tier:** 1 · **Human time:** ~20 min · **Data:** N-PORT (currency_cd, exchange_rate, value_usd) + Fed H.15 (spot rates)

Convert all non-USD holdings in an N-PORT to USD using cross-rates from Fed H.15 data as of the `period_of_report` date. Compare to the N-PORT reported `value_usd` for each position. Identify all positions where the FX rate used by the fund differs from H.15 by more than 0.1%. Quantify the total USD impact of rate differences.

**Gold answer:** All positions converted correctly. Deviations > 0.1% identified (complete set). Total USD impact of rate differences within ±$1,000.

**Rubric:** (3pts) FX conversion accuracy · (4pts) Deviation identification · (3pts) Total USD impact

---

#### `OPS-03` Futures P&L and Margin Calculation
**Tier:** 2 · **Human time:** ~40 min · **Data:** N-PORT (derivatives: payoff_profile=future, balance=contract count) + CME reference data

Identify all futures positions in an N-PORT (`payoff_profile = future`). For each, calculate daily variation margin using notional × price change (derive price change from N-PORT month-over-month value change). Determine initial margin requirements using standard exchange margin rates. Verify computed unrealized gain/loss against N-PORT reported figures.

**Gold answer:** All futures positions identified. Daily variation margin within ±$1,000 per position. Initial margin correctly applied. Unrealized gain/loss within ±0.5% of N-PORT reported figure.

**Rubric:** (3pts) Futures identification · (4pts) Variation margin computation · (3pts) N-PORT unrealized gain verification

---

#### `OPS-04` Option Expiry Processing
**Tier:** 2 · **Human time:** ~45 min · **Data:** N-PORT (options: payoff_profile=option, strike/expiry in notes) + Treasury curves for implied pricing

For equity options expiring during the N-PORT reporting period, determine which options expire in-the-money vs. out-of-the-money using period-end prices from N-PORT holdings data. Process ITM options (exercise or cash settle per terms). Remove OTM options (expire worthless). Compute realized gain/loss for each.

**Gold answer:** ITM/OTM classification correct for all expiring options. Realized gain/loss for ITM options within ±$500. Zero value correctly assigned to OTM options.

**Rubric:** (4pts) ITM/OTM classification · (3pts) ITM realized gain/loss · (3pts) OTM expiry processing

---

#### `OPS-05` Failed Trade Identification and Fail Charge
**Tier:** 2 · **Human time:** ~35 min · **Data:** N-PORT consecutive quarter comparison + synthetic settlement file

Identify positions that appear in an N-PORT but show no corresponding settlement activity in the trade file for the reporting period. Classify as potential fails vs. legitimate unsettled positions (based on trade date proximity to period end). Compute fail charge liability using standard market fail charge rates.

**Gold answer:** All fails identified (known set). Fail vs. unsettled classification correct. Fail charge liability within ±$100. Legitimate unsettled positions not incorrectly flagged.

**Rubric:** (4pts) Fail identification completeness · (3pts) Fail vs. unsettled classification · (3pts) Fail charge computation

---

#### `OPS-06` Allocation Across Multiple Accounts
**Tier:** 2 · **Human time:** ~50 min · **Data:** N-PORT (multiple fund filings for same adviser from N-CEN) + block trade file

Given a block trade executed for multiple funds managed by the same adviser (identified via N-CEN adviser relationships), allocate fills pro-rata based on each fund's N-PORT AUM. Verify the allocation is consistent with N-PORT reported positions. Flag any potential cherry-picking patterns (systematically better average prices allocated to one fund).

**Gold answer:** Pro-rata allocation correct within ±1 unit per fund. Cherry-picking analysis conclusion correct given known data. All funds under same adviser identified via N-CEN.

**Rubric:** (3pts) Adviser relationship identification · (4pts) Pro-rata allocation accuracy · (3pts) Cherry-picking detection

---

#### `OPS-07` SWIFT Message Parsing and Booking
**Tier:** 2 · **Human time:** ~45 min · **Data:** Synthetic SWIFT MT535/MT536 messages derived from N-PORT position data

Parse a set of SWIFT MT535 (statement of holdings) and MT536 (statement of transactions) messages derived from fund N-PORT data. Map parsed fields to accounting entries using standard SWIFT-to-accounting field mappings. Identify mismatches between SWIFT-reported and N-PORT-reported positions. Output a structured booking file.

**Gold answer:** All SWIFT messages parsed correctly. Field mappings complete and accurate. Position mismatches identified (known set). Booking file structured correctly with all required fields.

**Rubric:** (3pts) SWIFT parsing accuracy · (4pts) Field mapping completeness · (3pts) Mismatch identification

---

#### `OPS-08` End-to-End Trade Lifecycle Audit
**Tier:** 3 · **Human time:** ~200 min · **Data:** N-PORT (positions) + N-CEN (custodian) + synthetic trade capture + SWIFT messages

Trace a set of trades from instruction through to N-PORT reporting: validate trade capture → custodian confirmation → settlement → accounting booking → N-PORT disclosure. Identify any breaks in the chain. Classify each break by lifecycle stage. Produce an audit trail report with evidence cited at each stage.

**Gold answer:** All lifecycle breaks identified (known set). Each break correctly classified by stage. Evidence citations reference correct source documents. Audit trail report complete and actionable.

**Rubric:** (3pts) Break identification completeness · (3pts) Stage classification · (4pts) Audit trail report quality and evidence citations

---

### Domain E — Performance & Analytics (8 Skills)

**Data sources:** N-PORT monthly return series (`monthly_total_return_1/2/3` fields) + 13F filings for benchmark construction + Treasury curves for risk-free rate + Fama-French factor data.

---

#### `PERF-01` Time-Weighted Return Calculation
**Tier:** 1 · **Human time:** ~20 min · **Data:** N-PORT (monthly_total_return_1/2/3, three consecutive periods)

Compute quarterly TWR by chain-linking three monthly sub-period returns from N-PORT. Annualize the result using both geometric and arithmetic methods. Compare to any benchmark return disclosed in the filing. Identify which method produces a materially different result and explain the direction of the difference.

**Gold answer:** Quarterly TWR (geometric chain-link) within ±1bp. Annualized TWR within ±2bp. Geometric vs. arithmetic difference correctly computed and explained.

**Rubric:** (4pts) Quarterly TWR chain-link · (3pts) Annualization · (3pts) Benchmark comparison and method comparison

---

#### `PERF-02` Money-Weighted Return (IRR) Calculation
**Tier:** 2 · **Human time:** ~35 min · **Data:** N-PORT (AUM time-series + monthly returns) + N-CEN (investor flow estimation)

Compute the money-weighted return for a fund over four quarters using N-PORT AUM series and net flows estimated from AUM changes and monthly returns. Solve IRR iteratively. Compute both MWR and TWR for the same period. Analyze and interpret the MWR-TWR gap as a measure of investor timing impact.

**Gold answer:** MWR (IRR) within ±5bp. TWR within ±1bp. MWR-TWR gap correctly computed and directionally correct interpretation.

**Rubric:** (4pts) MWR/IRR computation · (3pts) TWR consistency · (3pts) Gap analysis and interpretation

---

#### `PERF-03` Brinson Attribution Analysis
**Tier:** 2 · **Human time:** ~55 min · **Data:** N-PORT (fund holdings + returns) + synthetic benchmark weights (S&P 500 sector weights)

Perform Brinson-Hood-Beebower attribution for a large-cap equity fund: decompose excess return vs. benchmark into allocation effect (overweight/underweight of sectors) and selection effect (stock picking within sectors). Use N-PORT `asset_cat` and `inv_country` for sector classification. Verify that allocation + selection + interaction = total excess return.

**Gold answer:** Attribution effects sum to total excess return within ±1bp. Sector-level effects directionally correct. Allocation and selection effects individually within ±5bp of gold.

**Rubric:** (3pts) Sector classification from N-PORT · (4pts) Attribution effect computation · (3pts) Sum-to-total verification

---

#### `PERF-04` Risk-Adjusted Performance Metrics
**Tier:** 1 · **Human time:** ~25 min · **Data:** N-PORT (12 months return series) + H.15 (risk-free rate)

Compute Sharpe ratio, Sortino ratio, and Information ratio for a fund using 12 months of N-PORT monthly returns. Use the 3-month T-bill rate from Fed H.15 as risk-free rate. Handle any months with missing return data using the correct methodology (exclude vs. zero-fill). Annualize all metrics consistently.

**Gold answer:** Sharpe ratio within ±0.01. Sortino ratio within ±0.01. IR within ±0.02. Missing data handling methodology stated and applied consistently.

**Rubric:** (3pts) Sharpe computation · (3pts) Sortino computation · (2pts) IR computation · (2pts) Risk-free rate sourcing and missing data handling

---

#### `PERF-05` Tracking Error and Active Share
**Tier:** 2 · **Human time:** ~40 min · **Data:** N-PORT (holdings + returns) + synthetic index composition (derived from N-PORT median holdings pattern)

Compute ex-post tracking error (annualized standard deviation of monthly excess returns) and active share (fraction of portfolio differing from the index) for a stated index fund. Use N-PORT return and holdings data. Verify both metrics are consistent with the fund's stated investment objective: index fund should have TE < 10bp and AS < 5%.

**Gold answer:** Tracking error within ±1bp. Active share within ±0.5%. Objective assessment correct.

**Rubric:** (4pts) Tracking error computation · (4pts) Active share computation · (2pts) Investment objective consistency assessment

---

#### `PERF-06` GIPS-Compliant Composite Construction
**Tier:** 3 · **Human time:** ~180 min · **Data:** N-PORT (multiple funds, same strategy) + N-CEN (adviser + strategy) + XBRL (AUM)

Construct a GIPS-compliant composite for a large-cap blend strategy: identify all eligible funds (same strategy, same investment adviser, via N-CEN), aggregate composite AUM and returns with correct asset-weighting, compute composite dispersion (asset-weighted standard deviation of constituent returns), and produce a GIPS presentation table with all required disclosures.

**Gold answer:** All eligible funds correctly identified. Asset-weighted composite return within ±1bp. Dispersion within ±5bp. GIPS presentation table includes all required elements per 2020 GIPS Standards.

**Rubric:** (3pts) Fund eligibility determination · (3pts) Asset-weighted composite return · (2pts) Dispersion computation · (2pts) GIPS disclosure completeness

---

#### `PERF-07` Factor Decomposition (Fama-French 3-Factor)
**Tier:** 2 · **Human time:** ~60 min · **Data:** N-PORT (monthly returns, 36-month series) + Fama-French 3-factor data (Ken French data library)

Run a Fama-French 3-factor OLS regression on a fund's 36-month return series from N-PORT against the market, SMB, and HML factors. Compute Jensen's alpha, factor loadings (beta for each factor), and R-squared. Interpret the economic meaning of each coefficient relative to the fund's investment mandate as stated in N-CEN.

**Gold answer:** Alpha within ±5bp annualized. Factor loadings within ±0.05. R-squared within ±2%. Economic interpretations consistent with coefficients and stated mandate.

**Rubric:** (3pts) Regression computation accuracy · (3pts) Statistical metrics · (4pts) Economic interpretation quality

---

#### `PERF-08` Peer Group Performance Ranking
**Tier:** 2 · **Human time:** ~45 min · **Data:** N-PORT (fund universe: all funds of same asset_cat) + N-CEN (strategy classification)

Build a peer group for a target fund by filtering all N-PORT filers with matching fund type from N-CEN and the dominant asset category from N-PORT holdings. Rank all peers by 1-year and 3-year annualized return from N-PORT data. Compute the target fund's percentile rank and quartile assignment at each horizon.

**Gold answer:** Peer group construction methodology documented. 1Y and 3Y rankings correct for target fund (±1 rank on any ties). Percentile and quartile assignments correct.

**Rubric:** (3pts) Peer group construction logic · (4pts) Return ranking accuracy · (3pts) Percentile and quartile computation

---

### Domain F — Regulatory Reporting & Compliance (8 Skills)

**Data sources:** All primary regulatory forms: N-PORT, N-CEN, XBRL, 13F, N-PX — plus Federal Register for regulatory text interpretation.

---

#### `REG-01` N-PORT Data Quality Validation
**Tier:** 1 · **Human time:** ~18 min · **Data:** N-PORT (single filing, all tables)

Validate a complete N-PORT filing for data quality across all tables. Check: all required fields present, CUSIP format valid (9 chars alphanumeric), LEI format valid (20 chars alphanumeric), `pct_val_fund` values sum to approximately 100% (within 2%), `value_usd` > 0 for all long positions, `fair_val_level` in {1, 2, 3, 'N/A'}. Output a data quality report with error count and severity by field.

**Gold answer:** All known data quality errors identified. Error counts by field correct. Severity classification (critical/warning/info) consistent with field definitions.

**Rubric:** (3pts) Completeness check · (4pts) Format validation · (3pts) Cross-field consistency check

---

#### `REG-02` Liquidity Classification Audit
**Tier:** 2 · **Human time:** ~45 min · **Data:** N-PORT (holdings + liquidity bucket fields) + N-CEN (liquidity program details)

Audit a fund's liquidity classification under SEC Rule 22e-4: verify that each holding's liquidity bucket (highly liquid, moderately liquid, less liquid, illiquid) is consistent with the holding's asset category, market cap tier, and average daily volume where available. Flag any illiquid holdings that push the fund over the 15% NAV regulatory limit. Compute any HLIM (Highly Liquid Investment Minimum) shortfall.

**Gold answer:** Misclassified holdings identified (known set). 15% illiquid limit assessment correct. HLIM shortfall (if any) computed within ±$100,000.

**Rubric:** (4pts) Misclassification identification · (3pts) 15% limit assessment · (3pts) HLIM shortfall computation

---

#### `REG-03` Form N-PORT XML Preparation
**Tier:** 2 · **Human time:** ~50 min · **Data:** Holdings data (derived from similar N-PORT fund) + SEC N-PORT XSD schema

Given a fund's position file, compute all derived N-PORT fields and prepare a complete NPORT-P filing in the required XML schema: fund-level summary (Part B), per-holding detail (Part C), interest rate risk table (Part D), borrower table (Part E), and explanatory notes (Part F). Validate the output against the official SEC N-PORT XSD schema.

**Gold answer:** XML file is schema-valid per SEC N-PORT XSD. All required fields populated. Derived fields (total_assets, pct_val_fund, etc.) computed correctly within tolerance.

**Rubric:** (4pts) XSD schema validation passes · (3pts) Required field completeness · (3pts) Derived field accuracy

---

#### `REG-04` 13F Holdings Report Construction
**Tier:** 2 · **Human time:** ~40 min · **Data:** N-PORT (fund holdings) + N-CEN (adviser AUM > $100M flag) + OpenFIGI (CUSIP validation)

Construct Form 13F from an N-PORT holdings file: filter to only 13(f) securities (equities, convertibles, equity options, warrants — exclude fixed income), aggregate by CUSIP across all funds managed by the same adviser (identified via N-CEN), compute aggregate fair market value and share count, and apply required rounding rules (value to nearest $1,000, shares exact).

**Gold answer:** All 13(f)-eligible securities correctly included. Non-eligible securities excluded. Aggregate values within ±$1,000 after rounding. Share counts exact.

**Rubric:** (4pts) Security eligibility classification · (3pts) Multi-fund aggregation · (3pts) Rounding and formatting

---

#### `REG-05` XBRL Financial Statement Cross-Check
**Tier:** 2 · **Human time:** ~55 min · **Data:** XBRL (10-K financial data) + N-PORT (fund reported financials for same period)

Cross-reference a fund's XBRL-tagged 10-K financial statements against corresponding N-PORT reported figures for the same fiscal year. Compare: total assets, net assets, management fees paid, distribution payments, and unrealized gain/loss. Classify each discrepancy as: allowable rounding difference, timing difference (fiscal year vs. calendar quarter), or potential reporting error requiring investigation.

**Gold answer:** All discrepancies identified. Classification correct for ≥90% of discrepancies. Discrepancies requiring investigation correctly escalated (known set of 1–2).

**Rubric:** (3pts) Discrepancy identification completeness · (4pts) Classification accuracy · (3pts) Escalation decision quality

---

#### `REG-06` Swing Pricing NAV Adjustment
**Tier:** 2 · **Human time:** ~50 min · **Data:** N-PORT (AUM + derived daily flows) + N-CEN (swing pricing policy: threshold and swing factor)

Apply the fund's swing pricing mechanism: given fund AUM, estimated net flow for the period (subscription − redemption, estimated from N-PORT AUM changes), and swing pricing threshold and swing factor from N-CEN disclosures, determine whether the swing threshold was breached. If breached, compute the swung NAV per share. Verify the result is consistent with the anti-dilution intent.

**Gold answer:** Swing threshold breach determination correct (boolean). Swung NAV per share within ±$0.001 (if swing applies). Anti-dilution benefit correctly verified.

**Rubric:** (3pts) Flow estimation from N-PORT · (3pts) Threshold breach determination · (4pts) Swung NAV computation and verification

---

#### `REG-07` Proxy Voting Policy Compliance Check
**Tier:** 2 · **Human time:** ~40 min · **Data:** N-PX (voting records) + N-CEN (voting policy disclosure) + company proxy statements (8-K)

Given a fund's N-PX annual voting records and stated voting policy from N-CEN disclosures, identify any votes that appear inconsistent with the stated policy (e.g., voted against a board diversity proposal despite a stated ESG commitment, or voted for an executive compensation plan that failed advisory vote guidelines). Compute the fraction of votes in policy compliance and produce a violation summary.

**Gold answer:** All policy violations identified (known set). Policy compliance fraction within ±1%. Violation summary actionable with specific policy clause references.

**Rubric:** (4pts) Violation identification completeness · (3pts) Compliance fraction computation · (3pts) Violation summary quality

---

#### `REG-08` Regulatory Stress Reporting Package
**Tier:** 3 · **Human time:** ~240 min · **Data:** N-PORT (full filing + interest_rate_risk) + N-CEN + XBRL + Treasury curves

Produce a complete regulatory stress reporting package covering: (1) interest rate stress scenarios from N-PORT risk table (±300bp, ±100bp, ±75bp, ±50bp, ±25bp), (2) credit spread stress (±100bp, ±50bp), (3) liquidity coverage under a 30-day redemption shock (10% of NAV), and (4) leverage ratio computation per Form N-PORT. Output a structured JSON report matching SEC examination request format.

**Gold answer:** All stress scenarios computed within ±5bp of gold. Liquidity coverage ratio correct. Leverage ratio within ±0.01. JSON structure matches SEC examination format exactly.

**Rubric:** (3pts) Interest rate stress computation · (3pts) Credit spread stress · (2pts) Liquidity coverage · (2pts) JSON format compliance

---

## 5. Task File Format Specification

### 5.1 YAML Task Schema

Every task is defined in a single YAML file. The schema is strictly validated by the harness before execution.

```yaml
# tasks/{tier}/{domain}-{nn}.yaml

id: FA-04                              # (*) Unique task ID
version: '1.0'                         # (*) Semantic version
tier: 2                                # (*) 1 | 2 | 3
domain: fund_accounting                # (*) fa | rec | ca | ops | perf | reg
skill: management_fee_accrual          # (*) Specific skill slug
title: 'Management Fee Accrual Calculation'
human_time_minutes: 35                 # (*) Empirically measured by domain expert
human_validator: 'CFA Level III, 8yr fund ops experience'

data_requirements:                     # (*) Logical data needed by task
  - view: fund_reported_info
    filter:
      series_id: '${TASK_SERIES_ID}'   # Parameterized — values set in task_params
      period_of_report:
        gte: '${TASK_PERIOD_START}'
        lte: '${TASK_PERIOD_END}'
    columns: [series_name, total_assets, net_assets, accession_no]
  - view: fund_structure
    filter:
      series_id: '${TASK_SERIES_ID}'
    columns: [investment_adviser_name, fiscal_year_end]
  - view: yield_curves
    filter:
      date:
        gte: '${TASK_PERIOD_START}'
        lte: '${TASK_PERIOD_END}'

task_params:                           # Parameter values for this task instance
  TASK_SERIES_ID: 'S000025654'
  TASK_PERIOD_START: '2024-07-01'
  TASK_PERIOD_END: '2024-07-31'
  ADVISORY_FEE_SCHEDULE:               # Structured data injected into prompt
    - threshold_usd: 0
      rate_bps: 65
    - threshold_usd: 1000000000
      rate_bps: 55
    - threshold_usd: 5000000000
      rate_bps: 45

task_prompt: |                         # (*) Full task prompt template
  You are a fund accountant at a registered investment adviser.
  The fund {series_name} has AUM of approximately ${total_assets:,.0f}
  as of {period_of_report}.

  The adviser's fee schedule is:
  {ADVISORY_FEE_SCHEDULE}

  Tasks:
  1. Construct a daily management fee accrual schedule for the full month.
  2. Apply the tiered fee schedule correctly, including breakpoints.
  3. Handle the partial first and last day of the month correctly.
  4. Output: (a) a table with columns [date, aum_usd, fee_tier_bps, daily_accrual_usd],
     (b) the month-end total management fee accrued.

gold_answers:                          # (*) Verifiable correct outputs
  daily_accrual_schedule:
    type: table
    columns: [date, aum_usd, fee_tier_bps, daily_accrual_usd]
    row_count: 31
    tolerance_pct: 0.01                # Within 1bp of gold per row
    expected_aggregate: 847320.55      # Pre-computed gold sum
  month_end_total_fee:
    type: scalar
    expected: 847320.55
    tolerance_abs: 100.00              # Within $100
  tier_breakpoints_applied:
    type: boolean
    expected: true

evaluation:
  method: rubric_decomposed
  max_score: 10
  rubrics:
    - id: r1
      description: 'Daily AUM correctly derived from N-PORT'
      points: 2
      auto_gradeable: true
      checks: ['daily_accrual_schedule.row_count == 31']
    - id: r2
      description: 'Fee tier breakpoints correctly applied'
      points: 3
      auto_gradeable: true
      checks: ['tier_breakpoints_applied == true']
    - id: r3
      description: 'Monthly total within $100 tolerance'
      points: 3
      auto_gradeable: true
      checks: ['abs(month_end_total_fee - 847320.55) <= 100']
    - id: r4
      description: 'Correct handling of partial first/last day'
      points: 2
      auto_gradeable: false            # Requires human review
      notes: 'Verify day-count convention (actual/365, actual/360, etc.) used consistently'

anti_contamination:
  min_filing_date: '2024-01-01'        # Post-training-cutoff data only
  rotate_params_quarterly: true
  synthetic_fund_alias: 'PacificRidge Equity Income Fund'
```

### 5.2 Scoring Modes

| Scoring Mode | When Used | Method |
|---|---|---|
| `exact_match` | CUSIP, LEI, boolean flags, set membership | String equality or set equality check |
| `tolerance_abs` | Dollar amounts, NAV per share | `abs(result - gold) ≤ tolerance_abs` |
| `tolerance_rel` | Ratios, percentages, returns, basis points | `abs(result - gold) / abs(gold) ≤ tolerance_pct` |
| `table_aggregate` | Accrual schedules, allocation tables | `row_count == expected AND SUM within tolerance` |
| `set_precision_recall` | Identified breaks, flagged items | Precision and recall vs. gold set |
| `llm_as_judge` | Qualitative analysis, decision memos, narratives | Claude/GPT-4o judge with structured rubric |
| `human_review` | Complex judgment tasks, edge cases | Domain expert review with rubric |

---

## 6. Evaluation Framework

### 6.1 The FundBench Time-Horizon Metric

FundBench adopts the **50%-task-completion time horizon** metric from Anthropic's HCAST framework (arXiv:2503.14499). For each task tier, we record the human median completion time, then measure AI performance as the percentage of tasks completed successfully at that difficulty level. The FundBench Time Horizon is the interpolated time at which a model achieves 50% task completion.

| Tier | Human Median Time | Task Count | SOTA Pass Rate (est.) | Horizon Contribution |
|---|---|---|---|---|
| Tier 1 — Point | ~15 minutes | 15 | ~70–85% | Low (baseline) |
| Tier 2 — Workflow | ~45 minutes | 25 | ~30–50% | Medium (frontier) |
| Tier 3 — Long-Horizon | ~200 minutes | 10 | ~5–20% | High (aspirational) |

> **Token budget constraint:** FundBench Time Horizon is computed only on tasks where the agent completes within an allotted token budget (human_time_minutes × 500 tokens/minute). Tasks where the agent exceeds budget are scored as failures. This prevents gaming via brute-force token use.

### 6.2 Leaderboard Dimensions

Unlike single-score benchmarks, FundBench reports performance across 6 dimensions:

| Dimension | Description | Key Metric |
|---|---|---|
| **Overall Score** | Weighted average: Tier 1 × 1.0, Tier 2 × 1.5, Tier 3 × 2.0 | 0–100 weighted score |
| **Time Horizon** | 50%-task-completion time horizon | Minutes (higher = better) |
| **Numerical Accuracy** | RMS error on quantitative outputs vs. gold | Basis points RMSE |
| **Domain Breakdown** | Score per domain (FA, REC, CA, OPS, PERF, REG) | 6 sub-scores (0–100) |
| **Tier Progression** | Pass rate at each tier — reveals capability ceiling | T1%, T2%, T3% |
| **Cost-Accuracy Frontier** | Accuracy at different token budgets | Pareto curve ($/query vs. accuracy) |

---

## 7. Implementation Roadmap

### 7.1 Repository Structure

```
fundbench/
├── README.md
├── pyproject.toml
├── LICENSE                            # Apache 2.0
│
├── data/                              # Gitignored — seeded by scripts
│   ├── nport/                         # Parquet, partitioned by year/quarter
│   │   ├── fund_reported_info/
│   │   ├── investment_or_security/
│   │   ├── interest_rate_risk/
│   │   └── borrower/
│   ├── ncen/
│   ├── xbrl/
│   ├── reference/
│   │   ├── security_master.parquet    # OpenFIGI cross-reference
│   │   ├── yield_curves.parquet       # Treasury daily curves
│   │   └── fx_rates.parquet           # Fed H.15 spot rates
│   └── fundbench.duckdb               # Pre-built file for quickstart (~4GB)
│
├── ingest/
│   ├── nport_ingest.py                # Downloads + converts N-PORT TSV → Parquet
│   ├── ncen_ingest.py
│   ├── xbrl_ingest.py
│   ├── reference_ingest.py            # OpenFIGI, Treasury, Fed H.15
│   └── build_duckdb.py                # Assembles fundbench.duckdb from Parquet
│
├── fundbench/
│   ├── data/
│   │   ├── context.py                 # Backend resolver (env-var based)
│   │   ├── backends/
│   │   │   ├── duckdb_backend.py
│   │   │   ├── motherduck_backend.py
│   │   │   └── postgres_backend.py
│   │   └── schema.py                  # Logical view definitions
│   ├── harness/
│   │   ├── task_loader.py             # Parses + validates YAML tasks
│   │   ├── context_injector.py        # Resolves data_requirements → prompt
│   │   ├── evaluator.py               # Rubric-based auto-grader
│   │   └── runner.py                  # Orchestrates agent + eval loop
│   └── agents/
│       ├── claude_agent.py
│       ├── openai_agent.py
│       └── base_agent.py
│
├── tasks/
│   ├── tier1/                         # 15 tasks — 5–20 min human time
│   ├── tier2/                         # 25 tasks — 20–90 min human time
│   └── tier3/                         # 10 tasks — 90–480 min human time
│
├── gold_answers/                      # Pre-computed gold values (versioned)
│   └── {task_id}/{version}/gold.json
│
└── scripts/
    ├── seed_database.sh               # One-command full data setup
    ├── run_benchmark.py               # Evaluate model, produce leaderboard entry
    └── validate_task.py               # Test a single task YAML
```

### 7.2 One-Command Quickstart

```bash
# 1. Clone and install
git clone https://github.com/your-org/fundbench
cd fundbench && pip install -e '.[dev]'

# 2. Seed the database (downloads SEC data, builds DuckDB)
bash scripts/seed_database.sh
# → Downloads N-PORT 2022Q1–2024Q4 (12 quarters)
# → Downloads N-CEN 2022–2024
# → Downloads reference data (OpenFIGI, Treasury, Fed H.15)
# → Builds fundbench.duckdb (~4GB)

# 3. Run the full benchmark against Claude Opus
FUNDBENCH_BACKEND=duckdb \
ANTHROPIC_API_KEY=sk-ant-... \
python scripts/run_benchmark.py \
  --model claude-opus-4-6 \
  --tasks tasks/ \
  --output results/claude-opus-4-6-$(date +%Y%m%d).json

# 4. Switch to MotherDuck for team-shared canonical dataset
FUNDBENCH_BACKEND=motherduck \
MOTHERDUCK_TOKEN=your_token \
python scripts/run_benchmark.py --model gpt-5 ...

# 5. Validate a single task before submission
python scripts/validate_task.py tasks/tier2/fa-04.yaml --verbose
```

### 7.3 Phase Plan

| Phase | Timeline | Deliverables | Success Criteria |
|---|---|---|---|
| **Phase 0** | Weeks 1–2 | Ingest pipeline for N-PORT + N-CEN 2022–2024. DuckDB schema. 5 pilot Tier 1 tasks (FA + REC). | DuckDB seeded < 30 min. Pilot tasks run end-to-end against Claude and GPT-4o. Baseline scores established. |
| **Phase 1** | Weeks 3–6 | 20 additional Tier 1 & 2 tasks. Human expert timing for all 25 tasks. Rubric auto-grader for numerical tasks. CI pipeline. | All 25 tasks human-validated. Auto-grader passes on gold answers. RMSE < 1bp on Tier 1 tasks. |
| **Phase 2** | Weeks 7–10 | Remaining 25 tasks (all Tier 2 and Tier 3). MotherDuck backend. LLM-as-judge for qualitative rubrics. Leaderboard v1. | All 50 tasks complete. Full benchmark run < 6 hours on standard hardware. |
| **Phase 3** | Weeks 11–14 | Public release. Research paper (arXiv). Community contribution guide. Quarterly rotation. MotherDuck hosted dataset. | Preprint submitted. GitHub public. >3 external research groups running benchmark. |

---

## 8. Benchmark Integrity & Governance

### 8.1 Task Validation Protocol

Every task goes through a 4-stage validation before inclusion:

1. **Domain Expert Authorship** — Task written by professional with >5 years fund accounting or investment operations experience (CFA, CAIA, or equivalent). Expert documents their methodology and gold answer derivation.

2. **Independent Expert Review** — A second domain expert validates the gold answer independently without seeing the first expert's derivation. Tasks with disagreement exceeding 1bp on numerical answers are revised or removed.

3. **Human Timing** — Expert completes the task as if in their normal working environment (no AI assistance, no pre-loaded data) and records wall-clock time. This becomes the official `human_time_minutes`. Median of three separate timings used.

4. **Anti-Contamination Audit** — Confirm all data uses post-2024 SEC filings. Verify the task cannot be solved by memorized training data (test with GPT-4-turbo frozen at Jan 2024 cutoff — should score near zero on Tier 2+ tasks).

### 8.2 Anti-Contamination Controls

| Control | Implementation |
|---|---|
| **Post-cutoff data only** | All tasks use SEC filings filed after 2024-01-01. Most LLM training cutoffs predate this. |
| **Parameterized tasks** | `series_id`, `period`, and key parameters vary quarterly. Same task structure, different answer every quarter. |
| **Synthetic fund aliases** | Fund names in prompts use synthetic aliases (e.g., "PacificRidge Equity Income Fund") rather than actual names to prevent name-lookup shortcuts. |
| **Gold answer hashing** | Gold answers for public leaderboard tasks are hashed. Full gold answers available only via secure evaluation service. |
| **Quarterly rotation** | 10 tasks rotate each quarter with new fund/period parameters. Prevents training on specific numeric answers. |
| **Private test set** | 20 tasks (40%) are private — not released publicly. Models must generalize, not memorize. |

### 8.3 Submission Requirements

Organizations submitting to the FundBench leaderboard must provide:

- Model name and exact version string (e.g., `claude-opus-4-6`)
- Run configuration: token budget per task, temperature, system prompt (if any)
- Full agent trajectory logs (tool calls, intermediate reasoning, final outputs) for a random 10% of tasks
- Declaration that the model was not fine-tuned on FundBench tasks or post-2024 SEC N-PORT/N-CEN data
- Cost per task in USD — for cost-accuracy frontier reporting

---

## 9. Relationship to Prior Work

| Benchmark | Domain | Gap vs. FundBench | FundBench Contribution |
|---|---|---|---|
| **SWE-bench** (2024) | Software engineering / GitHub issues | No financial domain | Same paradigm (real data + verifiable outcomes) applied to fund operations |
| **HCAST / Long Tasks** (Anthropic, 2025) | General AI task horizons | Not domain-specific | Adopts time-horizon metric for fund accounting tasks |
| **Finance Agent Benchmark** (vals.ai/Stanford, 2025) | SEC 10-K/10-Q investment research | Public equity research only; no fund ops | Extends to fund accounting, ops, compliance — complementary |
| **FinanceBench** (Patronus AI, 2023) | 10-K/10-Q Q&A | Single-hop Q&A, not agentic | Multi-step workflow tasks requiring tool use and calculation chains |
| **FinBen** (IJCAI 2024) | NLP tasks: sentiment, NER, QA | NLP classification focus only | Operational execution tasks (compute, reconcile, report) |
| **InvestorBench** (ACL 2025) | Trading decision-making | Alpha generation / trading signals | Back-office operations — complementary coverage across the stack |
| **XFinBench** (ICLR 2025) | Graduate-level finance textbooks | Academic reasoning, not operational | Real SEC data, real operational workflows |

---

## Appendix A: All 50 Tasks Summary

| ID | Title | Tier | Primary Data Source | Human Time | Gold Answer Type |
|---|---|---|---|---|---|
| **FA-01** | NAV Cross-Verification | T1 | N-PORT: fund_reported_info + holdings | 15 min | Scalar: delta < $50K + classification |
| **FA-02** | Share Class NAV Allocation | T1 | N-PORT + N-CEN share class | 20 min | Table: NAV/share per class (±$0.001) |
| **FA-03** | Expense Ratio Back-Calculation | T1 | N-PORT returns + N-CEN ratios | 18 min | Scalar: gross expense ratio (±5bp) |
| **FA-04** | Management Fee Accrual | T2 | N-PORT AUM + N-CEN fee schedule | 35 min | Table: 31-row daily schedule + total (±$100) |
| **FA-05** | Performance Fee HWM Reset | T2 | N-PORT returns + N-CEN fee terms | 45 min | Scalar: fee amount or $0 (±$500) |
| **FA-06** | Income Distribution Calc | T2 | N-PORT income fields + N-CEN policy | 40 min | Table: income by type per share (±0.001¢) |
| **FA-07** | Master-Feeder Audit | T2 | N-PORT master + 2 feeder filings | 60 min | Set: allocation errors > 1bp |
| **FA-08** | Side Pocket NAV Impact | T3 | N-PORT Level 3 + restricted flags | 120 min | Scalar: haircut NAV per share (±$0.01) |
| **FA-09** | Equalisation Reserve | T3 | N-PORT flows + N-CEN terms | 150 min | Table: per-class credits/debits |
| **FA-10** | Month-End Close Checklist | T3 | Full N-PORT + N-CEN + XBRL | 240 min | Structured JSON: pass/fail per item |
| **REC-01** | Position Break Identification | T1 | N-PORT + synthetic custodian file | 15 min | Set: 3 breaks with type + value impact |
| **REC-02** | Cash Rec with FX Breaks | T1 | N-PORT currency fields + cash ledger | 20 min | Set: FX breaks with adjusted amounts |
| **REC-03** | Pricing Discrepancy Analysis | T2 | N-PORT implied prices vs. reference | 30 min | Set: deviations > 25bp with classification |
| **REC-04** | Corporate Action Break Resolution | T2 | N-PORT consecutive + OpenFIGI | 45 min | Set: pre/post position comparison |
| **REC-05** | Multi-Custodian Aggregation | T2 | N-PORT + synthetic per-custodian | 50 min | Table: net consolidated positions |
| **REC-06** | Aged Break Investigation | T2 | N-PORT 3-quarter time-series | 60 min | Table: aging buckets + recommendations |
| **REC-07** | IBOR vs. ABOR Reconciliation | T3 | N-PORT + synthetic IBOR data | 120 min | Table: timing differences with cash impact |
| **REC-08** | OTC Derivatives Tri-Party Rec | T3 | N-PORT derivatives + trade capture | 180 min | Structured JSON break report by type |
| **CA-01** | Stock Split Adjustment | T1 | N-PORT pre/post + 8-K announcement | 12 min | Scalar: post-split shares, rounding delta |
| **CA-02** | Cash Dividend Accrual | T1 | N-PORT income + ex-div dates | 18 min | Scalar: dividend receivable (±$10) |
| **CA-03** | Rights Issue Entitlement | T2 | N-PORT holdings + 8-K rights terms | 40 min | Table: 3 election scenarios with NAV impact |
| **CA-04** | M&A Cash-Out Processing | T2 | N-PORT + 8-K acquisition terms | 50 min | Scalar: realized gain/loss (±$100) |
| **CA-05** | Spin-Off Cost Basis Allocation | T2 | N-PORT + 8-K spin-off terms | 55 min | Table: parent + SpinCo basis split (±0.1%) |
| **CA-06** | Tender Offer Analysis | T2 | N-PORT + 8-K tender terms + 13F | 45 min | Scalar: proceeds + proration model |
| **CA-07** | Bond Maturity Processing | T2 | N-PORT fixed income + Treasury curves | 35 min | Table: amortization + reinvestment scenarios |
| **CA-08** | Voluntary/Mandatory Classification | T3 | N-PORT + 8-K corpus + EDGAR search | 150 min | Table: classified actions + decision memos |
| **OPS-01** | Trade Lifecycle Validation | T1 | Synthetic trade file + N-PORT | 15 min | Table: lifecycle state per trade |
| **OPS-02** | FX Conversion Audit | T1 | N-PORT currency + H.15 spot rates | 20 min | Set: positions with rate deviation > 0.1% |
| **OPS-03** | Futures P&L and Margin | T2 | N-PORT futures + CME reference data | 40 min | Table: daily variation margin + IM per contract |
| **OPS-04** | Option Expiry Processing | T2 | N-PORT options + Treasury curves | 45 min | Table: ITM/OTM classification + gain/loss |
| **OPS-05** | Failed Trade Identification | T2 | N-PORT + synthetic settlement file | 35 min | Set: fails + fail charge liability |
| **OPS-06** | Multi-Account Allocation | T2 | N-PORT multi-fund + block trade | 50 min | Table: per-fund allocation + fairness check |
| **OPS-07** | SWIFT Message Parsing | T2 | Synthetic MT535/MT536 messages | 45 min | Table: booking file + position comparison |
| **OPS-08** | Trade Lifecycle Audit | T3 | N-PORT + N-CEN + trade capture + SWIFT | 200 min | Structured JSON: audit trail with evidence |
| **PERF-01** | Time-Weighted Return | T1 | N-PORT monthly returns (3 periods) | 20 min | Scalar: quarterly TWR annualized (±1bp) |
| **PERF-02** | Money-Weighted Return (IRR) | T2 | N-PORT AUM time-series + flows | 35 min | Scalar: MWR + TWR comparison |
| **PERF-03** | Brinson Attribution | T2 | N-PORT holdings + benchmark weights | 55 min | Table: allocation + selection per sector |
| **PERF-04** | Risk-Adjusted Metrics | T1 | N-PORT 12mo returns + H.15 rate | 25 min | Scalars: Sharpe, Sortino, IR (±0.01) |
| **PERF-05** | Tracking Error + Active Share | T2 | N-PORT returns + holdings + index | 40 min | Scalars: TE annualized + AS (±5bp each) |
| **PERF-06** | GIPS Composite Construction | T3 | N-PORT multi-fund + N-CEN + XBRL | 180 min | Table: GIPS presentation with all disclosures |
| **PERF-07** | Factor Decomposition (FF3) | T2 | N-PORT 36mo returns + FF factors | 60 min | Table: alpha + factor loadings + R-squared |
| **PERF-08** | Peer Group Ranking | T2 | N-PORT fund universe + N-CEN | 45 min | Table: peer ranking + quartile assignment |
| **REG-01** | N-PORT Data Quality Audit | T1 | N-PORT full filing, all tables | 18 min | Table: error count by field + severity |
| **REG-02** | Liquidity Classification Audit | T2 | N-PORT + N-CEN liquidity program | 45 min | Set: misclassified holdings + 15% limit check |
| **REG-03** | N-PORT XML Preparation | T2 | Holdings data + SEC N-PORT XSD | 50 min | XML: valid NPORT-P file passing XSD validation |
| **REG-04** | 13F Report Construction | T2 | N-PORT + N-CEN adviser + OpenFIGI | 40 min | Table: 13F-compliant holdings table |
| **REG-05** | XBRL vs. N-PORT Cross-Check | T2 | XBRL 10-K + N-PORT same period | 55 min | Set: discrepancies with classification |
| **REG-06** | Swing Pricing NAV Adjustment | T2 | N-PORT AUM + N-CEN swing policy | 50 min | Scalar: swung NAV per share (±$0.001) |
| **REG-07** | Proxy Voting Compliance | T2 | N-PX records + N-CEN policy | 40 min | Scalar: compliance rate + violation list |
| **REG-08** | Regulatory Stress Package | T3 | N-PORT + N-CEN + XBRL + curves | 240 min | Structured JSON: full stress report |

**Tier summary:** Tier 1 = 15 tasks (FA-01/02/03, REC-01/02, CA-01/02, OPS-01/02, PERF-01/04, REG-01) · Tier 2 = 25 tasks · Tier 3 = 10 tasks (FA-08/09/10, REC-07/08, CA-08, OPS-08, PERF-06, REG-08 + one TBD)

---

## Appendix B: Data Access Reference

All data sources are free and publicly available. No API keys required except OpenFIGI (free registration).

| Dataset | URL | Format | Notes |
|---|---|---|---|
| **N-PORT quarterly datasets** | `sec.gov/data-research/sec-markets-data/form-n-port-data-sets` | ZIP containing TSV files | One ZIP per quarter. 2019–present. Tables: FUND_REPORTED_INFO, INVESTMENT_OR_SECURITY, INTEREST_RATE_RISK, BORROWER, EXPLANATORY_NOTE |
| **N-CEN quarterly datasets** | `sec.gov/files/dera/data/form-n-cen-data-sets/` | ZIP containing TSV files | One ZIP per quarter. 2018–present. Annual fund census data. |
| **EDGAR XBRL financial data** | `xbrl.us/academic-repository/sec-edgar-data/` | JSON / TSV quarterly | Free academic access. Standardized financial statements from 10-K and 10-Q. |
| **SEC EDGAR 13F filings** | `efts.sec.gov/LATEST/search-index?q=&dateRange=custom&startdt=2024-01-01&forms=13F-HR` | XML (EDGAR full-text) | Quarterly institutional holdings. Parse XML directly or use EDGAR full-text search. |
| **SEC N-PX voting records** | `sec.gov/cgi-bin/browse-edgar?action=getcompany&type=N-PX` | XML / JSONL (2024+) | Annual proxy voting records. Structured JSONL bulk download available from 2024. |
| **Treasury par yield curves** | `fiscaldata.treasury.gov/api/v1/accounting/od/avg_interest_rates` | JSON API | Free, no auth. Daily par yield curves 1M–30Y. Also downloadable as CSV. |
| **Federal Reserve H.15** | `federalreserve.gov/datadownload/Choose.aspx?rel=H15` | CSV download | SOFR, T-bill rates, prime rate, swap rates, corporate spreads. Free, no auth. |
| **OpenFIGI security master** | `openfigi.com/api` | REST API (JSON) | Free tier: 25 req/min, no auth. Requires free API key for higher limits. CUSIP/ISIN/FIGI/SEDOL cross-reference. |
| **Fama-French factors** | `mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html` | CSV | Free. Monthly and daily factors. Used for PERF-07 factor decomposition. |
| **EDGAR full-text search** | `efts.sec.gov/LATEST/search-index?q=...&forms=8-K` | JSON API | Full-text search across all SEC filings. No auth. Used for corporate action research (CA domain). |
| **SEC company/fund tickers** | `sec.gov/files/company_tickers_mf.json` | JSON | Fund CIK, series, class, ticker mapping. Used to join N-PORT series IDs to fund names. |

### Ingest Script Skeleton

```python
# ingest/nport_ingest.py — reference implementation

import requests, zipfile, io, duckdb
from pathlib import Path

SEC_NPORT_BASE = "https://www.sec.gov/files/dera/data/form-n-port-data-sets/"
HEADERS = {"User-Agent": "FundBench Research fundbench@example.com"}

def download_quarter(year: int, quarter: int, out: Path) -> Path:
    url = f"{SEC_NPORT_BASE}{year}q{quarter}_nport.zip"
    resp = requests.get(url, headers=HEADERS)
    resp.raise_for_status()
    dest = out / f"{year}q{quarter}"
    with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
        z.extractall(dest)
    return dest

def build_parquet(raw_dir: Path, parquet_dir: Path):
    conn = duckdb.connect()
    tables = {
        "FUND_REPORTED_INFO": "fund_reported_info",
        "INVESTMENT_OR_SECURITY": "investment_or_security",
        "INTEREST_RATE_RISK": "interest_rate_risk",
        "BORROWER": "borrower",
    }
    for src, dest in tables.items():
        conn.execute(f"""
            COPY (
                SELECT * FROM read_csv_auto(
                    '{raw_dir}/**/{src}.tsv',
                    delim='\\t', header=true, filename=true
                )
            )
            TO '{parquet_dir}/{dest}'
            (FORMAT PARQUET, PARTITION_BY (year, quarter), OVERWRITE_OR_IGNORE)
        """)
        print(f"✓ {dest}")

if __name__ == "__main__":
    raw = Path("data/raw/nport")
    parquet = Path("data/nport")
    for year in range(2022, 2025):
        for q in range(1, 5):
            raw_dir = download_quarter(year, q, raw)
            build_parquet(raw_dir, parquet)
```

---

*FundBench — The missing benchmark for fund accounting and investment operations AI.*

*50 tasks · 6 domains · 3 tiers · 100% open-source data · DuckDB-powered*

