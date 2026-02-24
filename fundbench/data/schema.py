"""Backend-agnostic logical view definitions for FundBench."""

from __future__ import annotations

from dataclasses import dataclass, field


class ViewNotFoundError(Exception):
    """Raised when a query references a view that does not exist."""


@dataclass(frozen=True)
class ColumnDef:
    """Definition of a single column in a logical view."""

    name: str
    type: str  # "str" | "float" | "int" | "date" | "bool"
    nullable: bool = True


@dataclass(frozen=True)
class ViewDefinition:
    """Definition of a logical view: columns, primary key, default sort."""

    columns: tuple[ColumnDef, ...] = field(default_factory=tuple)
    primary_key: tuple[str, ...] = field(default_factory=tuple)
    default_sort: tuple[str, ...] = field(default_factory=tuple)


# ---------------------------------------------------------------------------
# View definitions — 7 logical views per spec §3.2
# ---------------------------------------------------------------------------

VIEW_DEFINITIONS: dict[str, ViewDefinition] = {
    # ── fund_reported_info ────────────────────────────────────────────
    "fund_reported_info": ViewDefinition(
        columns=(
            ColumnDef("accession_no", "str", nullable=False),
            ColumnDef("period_of_report", "str"),
            ColumnDef("series_id", "str"),
            ColumnDef("series_name", "str"),
            ColumnDef("total_assets", "float"),
            ColumnDef("net_assets", "float"),
            ColumnDef("net_asset_val", "float"),
            ColumnDef("monthly_total_return_1", "float"),
            ColumnDef("monthly_total_return_2", "float"),
            ColumnDef("monthly_total_return_3", "float"),
            ColumnDef("net_realize_gain_nonderiv_mon1", "float"),
            ColumnDef("net_realize_gain_nonderiv_mon2", "float"),
            ColumnDef("net_realize_gain_nonderiv_mon3", "float"),
            ColumnDef("borrowing_pay_within_1yr", "float"),
        ),
        primary_key=("accession_no",),
        default_sort=("period_of_report", "series_id"),
    ),
    # ── investment_or_security ────────────────────────────────────────
    "investment_or_security": ViewDefinition(
        columns=(
            ColumnDef("accession_no", "str", nullable=False),
            ColumnDef("holding_id", "str", nullable=False),
            ColumnDef("name", "str"),
            ColumnDef("lei", "str"),
            ColumnDef("cusip", "str"),
            ColumnDef("isin", "str"),
            ColumnDef("balance", "float"),
            ColumnDef("units", "str"),
            ColumnDef("currency_cd", "str"),
            ColumnDef("exchange_rate", "float"),
            ColumnDef("value_usd", "float"),
            ColumnDef("pct_val_fund", "float"),
            ColumnDef("payoff_profile", "str"),
            ColumnDef("asset_cat", "str"),
            ColumnDef("issuer_cat", "str"),
            ColumnDef("inv_country", "str"),
            ColumnDef("fair_val_level", "str"),
            ColumnDef("is_restricted_sec", "str"),
        ),
        primary_key=("accession_no", "holding_id"),
        default_sort=("accession_no", "name"),
    ),
    # ── interest_rate_risk ────────────────────────────────────────────
    "interest_rate_risk": ViewDefinition(
        columns=(
            ColumnDef("accession_no", "str", nullable=False),
            ColumnDef("currency_cd", "str", nullable=False),
            ColumnDef("dv01", "float"),
            ColumnDef("dvbp", "float"),
            ColumnDef("pct_change_3mo_up", "float"),
            ColumnDef("pct_change_3mo_down", "float"),
            ColumnDef("pct_change_1yr_up", "float"),
            ColumnDef("pct_change_1yr_down", "float"),
            ColumnDef("pct_change_5yr_up", "float"),
            ColumnDef("pct_change_5yr_down", "float"),
            ColumnDef("pct_change_10yr_up", "float"),
            ColumnDef("pct_change_10yr_down", "float"),
            ColumnDef("pct_change_30yr_up", "float"),
            ColumnDef("pct_change_30yr_down", "float"),
        ),
        primary_key=("accession_no", "currency_cd"),
        default_sort=("accession_no",),
    ),
    # ── fund_structure ────────────────────────────────────────────────
    "fund_structure": ViewDefinition(
        columns=(
            ColumnDef("cik", "str"),
            ColumnDef("series_id", "str", nullable=False),
            ColumnDef("registrant_name", "str"),
            ColumnDef("series_name", "str"),
            ColumnDef("fiscal_year_end", "str"),
            ColumnDef("fund_type", "str"),
            ColumnDef("is_master_fund", "str"),
            ColumnDef("is_feeder_fund", "str"),
            ColumnDef("custodian_name", "str"),
            ColumnDef("transfer_agent_name", "str"),
            ColumnDef("investment_adviser_name", "str"),
            ColumnDef("total_net_assets_mon1", "float"),
            ColumnDef("total_net_assets_mon2", "float"),
            ColumnDef("total_net_assets_mon3", "float"),
            ColumnDef("total_net_assets_mon4", "float"),
            ColumnDef("total_net_assets_mon5", "float"),
            ColumnDef("total_net_assets_mon6", "float"),
            ColumnDef("total_net_assets_mon7", "float"),
            ColumnDef("total_net_assets_mon8", "float"),
            ColumnDef("total_net_assets_mon9", "float"),
            ColumnDef("total_net_assets_mon10", "float"),
            ColumnDef("total_net_assets_mon11", "float"),
            ColumnDef("total_net_assets_mon12", "float"),
            ColumnDef("has_swing_pricing", "str"),
            ColumnDef("has_liquidity_fee", "str"),
        ),
        primary_key=("series_id",),
        default_sort=("series_id",),
    ),
    # ── security_master ───────────────────────────────────────────────
    "security_master": ViewDefinition(
        columns=(
            ColumnDef("cusip", "str", nullable=False),
            ColumnDef("isin", "str"),
            ColumnDef("figi", "str"),
            ColumnDef("sedol", "str"),
            ColumnDef("name", "str"),
            ColumnDef("issuer", "str"),
            ColumnDef("asset_class", "str"),
            ColumnDef("sector", "str"),
            ColumnDef("country_of_risk", "str"),
            ColumnDef("currency", "str"),
            ColumnDef("exchange", "str"),
        ),
        primary_key=("cusip",),
        default_sort=("cusip",),
    ),
    # ── yield_curves ──────────────────────────────────────────────────
    "yield_curves": ViewDefinition(
        columns=(
            ColumnDef("date", "str", nullable=False),
            ColumnDef("maturity_1mo", "float"),
            ColumnDef("maturity_3mo", "float"),
            ColumnDef("maturity_6mo", "float"),
            ColumnDef("maturity_1yr", "float"),
            ColumnDef("maturity_2yr", "float"),
            ColumnDef("maturity_5yr", "float"),
            ColumnDef("maturity_10yr", "float"),
            ColumnDef("maturity_30yr", "float"),
        ),
        primary_key=("date",),
        default_sort=("date",),
    ),
    # ── fx_rates ──────────────────────────────────────────────────────
    "fx_rates": ViewDefinition(
        columns=(
            ColumnDef("date", "str", nullable=False),
            ColumnDef("currency_pair", "str", nullable=False),
            ColumnDef("spot_rate", "float"),
            ColumnDef("source", "str"),
        ),
        primary_key=("date", "currency_pair"),
        default_sort=("date", "currency_pair"),
    ),
}


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def get_view_definition(view_name: str) -> ViewDefinition:
    """Return the ViewDefinition for *view_name*, or raise ViewNotFoundError."""
    validate_view_name(view_name)
    return VIEW_DEFINITIONS[view_name]


def get_view_columns(view_name: str) -> list[str]:
    """Return ordered column names for *view_name*."""
    return [col.name for col in get_view_definition(view_name).columns]


def validate_view_name(name: str) -> None:
    """Raise ViewNotFoundError if *name* is not a known view."""
    if name not in VIEW_DEFINITIONS:
        available = ", ".join(sorted(VIEW_DEFINITIONS))
        raise ViewNotFoundError(
            f"Unknown view '{name}'. Available views: {available}"
        )


def validate_columns(view_name: str, columns: list[str]) -> None:
    """Raise ValueError if any column is not valid for *view_name*."""
    valid = set(get_view_columns(view_name))
    invalid = [c for c in columns if c not in valid]
    if invalid:
        raise ValueError(
            f"Invalid column(s) for view '{view_name}': {invalid}"
        )
