## ADDED Requirements

### Requirement: N-PORT filing ingest
The system SHALL download SEC EDGAR N-PORT quarterly data set ZIP files, extract the TSV files (FUND_REPORTED_INFO, INVESTMENT_OR_SECURITY, INTEREST_RATE_RISK, BORROWER, EXPLANATORY_NOTE), and convert them to partitioned Parquet files organized by year and quarter.

#### Scenario: Download and convert a single quarter
- **WHEN** the user runs `python ingest/nport_ingest.py --year 2024 --quarter 3`
- **THEN** the system downloads the N-PORT ZIP from SEC EDGAR, extracts all TSV tables, writes Parquet files to `data/nport/<table_name>/year=2024/quarter=3/`, and prints a summary of row counts per table

#### Scenario: SEC rate limiting compliance
- **WHEN** the ingest script makes HTTP requests to SEC EDGAR
- **THEN** all requests SHALL include a `User-Agent` header in the format `FundBench Research <email>`, and the system SHALL NOT exceed 10 requests per second

#### Scenario: Incremental re-ingest
- **WHEN** Parquet files already exist for a given year/quarter
- **THEN** the system SHALL skip the download unless `--force` is specified

### Requirement: N-CEN filing ingest
The system SHALL download SEC EDGAR N-CEN quarterly data set ZIP files, extract the TSV files, and convert them to Parquet files containing fund structure data (fund type, custodian, transfer agent, adviser, AUM, fee structures, swing pricing flags).

#### Scenario: N-CEN quarterly download
- **WHEN** the user runs `python ingest/ncen_ingest.py --year 2024 --quarter 3`
- **THEN** the system downloads the N-CEN ZIP, extracts TSV files, and writes Parquet to `data/ncen/year=2024/quarter=3/`

### Requirement: XBRL financial data ingest
The system SHALL download XBRL-tagged financial statement data (10-K, 10-Q) from the SEC EDGAR XBRL repository and convert to Parquet format with standardized column names for income statements, balance sheets, and cash flow statements.

#### Scenario: XBRL quarterly download
- **WHEN** the user runs `python ingest/xbrl_ingest.py --year 2024 --quarter 3`
- **THEN** the system downloads XBRL financial data and writes Parquet files to `data/xbrl/year=2024/quarter=3/`

### Requirement: Reference data ingest
The system SHALL download and normalize reference data from four external sources: Treasury par yield curves (daily, 1M–30Y maturities), Federal Reserve H.15 interest rates (SOFR, T-bill, prime, swap rates), OpenFIGI security cross-reference (CUSIP/ISIN/FIGI/SEDOL mapping), and Fama-French 3-factor monthly data.

#### Scenario: Treasury yield curve download
- **WHEN** the user runs `python ingest/reference_ingest.py --source treasury --start 2022-01-01 --end 2024-12-31`
- **THEN** the system downloads daily par yield curves from the Treasury Fiscal Data API and writes `data/reference/yield_curves.parquet` with columns `[date, maturity_1mo, maturity_3mo, maturity_6mo, maturity_1yr, maturity_2yr, maturity_5yr, maturity_10yr, maturity_30yr]`

#### Scenario: Fed H.15 rates download
- **WHEN** the user runs `python ingest/reference_ingest.py --source h15`
- **THEN** the system downloads H.15 selected interest rates and writes `data/reference/fx_rates.parquet` with columns `[date, currency_pair, spot_rate, source]`

#### Scenario: OpenFIGI security master
- **WHEN** the user runs `python ingest/reference_ingest.py --source openfigi`
- **THEN** the system queries the OpenFIGI API for all CUSIPs found in N-PORT data, respecting the 25 req/min free tier limit, and writes `data/reference/security_master.parquet`

#### Scenario: Fama-French factor download
- **WHEN** the user runs `python ingest/reference_ingest.py --source fama-french`
- **THEN** the system downloads monthly Fama-French 3-factor data and writes `data/reference/fama_french.parquet` with columns `[date, mkt_rf, smb, hml, rf]`

### Requirement: DuckDB assembly
The system SHALL assemble all Parquet files into a single `fundbench.duckdb` database file with views matching the logical schema, creating indexes on primary key columns for query performance.

#### Scenario: Build DuckDB from Parquet
- **WHEN** the user runs `python ingest/build_duckdb.py`
- **THEN** the system reads all Parquet files from `data/`, creates tables in `data/fundbench.duckdb` for each data source, creates the logical views (`fund_reported_info`, `investment_or_security`, `interest_rate_risk`, `fund_structure`, `security_master`, `yield_curves`, `fx_rates`), and prints row counts per view

#### Scenario: Idempotent rebuild
- **WHEN** `data/fundbench.duckdb` already exists and the user runs `python ingest/build_duckdb.py`
- **THEN** the system SHALL drop and recreate all tables and views (full rebuild)

### Requirement: One-command seed script
The system SHALL provide `scripts/seed_database.sh` that orchestrates the full ingest pipeline: downloads all data sources for the configured date range, converts to Parquet, and builds the DuckDB file.

#### Scenario: Full seed from scratch
- **WHEN** the user runs `bash scripts/seed_database.sh`
- **THEN** the system downloads N-PORT (2022Q1–2024Q4), N-CEN (2022–2024), XBRL, and all reference data, then builds `data/fundbench.duckdb`

#### Scenario: Seed with custom date range
- **WHEN** the user runs `bash scripts/seed_database.sh --start-year 2024 --end-year 2024`
- **THEN** only 2024 data is downloaded and ingested
