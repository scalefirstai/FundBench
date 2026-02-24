## ADDED Requirements

### Requirement: Backend selection via environment variable
The system SHALL select the active data backend based on the `FUNDBENCH_BACKEND` environment variable. Supported values are `duckdb` (local file), `duckdb_mem` (in-memory), `motherduck` (cloud), and `postgres` (enterprise).

#### Scenario: DuckDB local backend
- **WHEN** `FUNDBENCH_BACKEND=duckdb` is set
- **THEN** the system connects to the local `data/fundbench.duckdb` file and all queries execute against it

#### Scenario: DuckDB in-memory backend
- **WHEN** `FUNDBENCH_BACKEND=duckdb_mem` is set
- **THEN** the system creates an in-memory DuckDB instance and loads only the data subset needed for the current task

#### Scenario: MotherDuck cloud backend
- **WHEN** `FUNDBENCH_BACKEND=motherduck` is set and `MOTHERDUCK_TOKEN` is provided
- **THEN** the system connects to MotherDuck using the token and queries the shared canonical dataset

#### Scenario: Postgres backend
- **WHEN** `FUNDBENCH_BACKEND=postgres` is set and `DATABASE_URL` is provided
- **THEN** the system connects to the Postgres instance and queries via the same logical views

#### Scenario: Missing environment variable
- **WHEN** `FUNDBENCH_BACKEND` is not set
- **THEN** the system SHALL default to `duckdb` and log a warning that no backend was explicitly configured

### Requirement: Backend protocol interface
The system SHALL define a `DataBackend` Protocol with methods that all backend implementations MUST satisfy: `query(view: str, filter: dict, columns: list[str], limit: int | None) -> list[dict]` and `get_connection()`.

#### Scenario: Query a logical view
- **WHEN** `backend.query("fund_reported_info", filter={"series_id": "S000002848"}, columns=["series_name", "net_assets"])` is called
- **THEN** the backend returns a list of dicts matching the filter, with only the requested columns, regardless of which physical backend is active

#### Scenario: Backend returns consistent types
- **WHEN** the same query is executed against DuckDB and Postgres backends with identical data
- **THEN** both backends SHALL return identical result sets with the same column names and compatible Python types (str, int, float, None)

### Requirement: Logical schema views
All backends SHALL expose the following logical views with identical column names and types: `fund_reported_info`, `investment_or_security`, `interest_rate_risk`, `fund_structure`, `security_master`, `yield_curves`, `fx_rates`. View definitions are maintained in `fundbench/data/schema.py`.

#### Scenario: View column consistency
- **WHEN** any backend is queried for the `fund_reported_info` view
- **THEN** the result SHALL contain columns `accession_no`, `period_of_report`, `series_id`, `series_name`, `total_assets`, `net_assets`, `net_asset_val`, `monthly_total_return_1`, `monthly_total_return_2`, `monthly_total_return_3`

#### Scenario: View availability
- **WHEN** a backend is initialized
- **THEN** all 7 logical views SHALL be queryable, and querying a non-existent view SHALL raise a `ViewNotFoundError`

### Requirement: Backend factory
The system SHALL provide a `get_backend()` factory function in `fundbench/data/context.py` that reads the environment variable and returns the appropriate `DataBackend` implementation.

#### Scenario: Factory returns correct backend
- **WHEN** `get_backend()` is called with `FUNDBENCH_BACKEND=motherduck`
- **THEN** it returns a `MotherDuckBackend` instance configured with the `MOTHERDUCK_TOKEN`

#### Scenario: Factory caches backend instance
- **WHEN** `get_backend()` is called multiple times within the same process
- **THEN** it SHALL return the same backend instance (singleton per process)
