#!/usr/bin/env python3
"""Generate all 50 FundBench task YAML files and gold answer JSON files."""

import json
import yaml
from pathlib import Path

ROOT = Path("/Volumes/D/Projects/FundBench")
TASKS_DIR = ROOT / "tasks"
GOLD_DIR = ROOT / "gold_answers"

# ── Task definitions (all 50 tasks) ──────────────────────────────────────

TASKS = [
    # ── TIER 1: Fund Accounting ──
    {
        "id": "FA-01", "tier": 1, "domain": "fund_accounting", "skill": "nav_cross_verification",
        "title": "NAV Cross-Verification from N-PORT Filing", "human_time_minutes": 15,
        "data_requirements": [
            {"view": "fund_reported_info", "filter": {"series_id": "${TASK_SERIES_ID}", "period_of_report": "${TASK_PERIOD}"}, "columns": ["accession_no", "series_name", "total_assets", "net_assets", "net_asset_val"]},
            {"view": "investment_or_security", "filter": {"join": "fund_reported_info.accession_no"}, "columns": ["name", "cusip", "value_usd", "pct_val_fund", "fair_val_level", "asset_cat"], "limit": 500},
        ],
        "task_params": {"TASK_SERIES_ID": "S000002848", "TASK_PERIOD": "2024-09-30"},
        "task_prompt": "You are a fund accountant verifying the NAV for {{ synthetic_fund_alias }}.\n\nFund-level data:\n{{ data_json('fund_reported_info') }}\n\nPosition-level holdings (top 500 by value):\n{{ data_json('investment_or_security') }}\n\nTasks:\n1. Sum all position value_usd fields to compute total holdings value.\n2. Compare the sum to the fund's reported net_assets. Compute the absolute delta and the percentage deviation.\n3. Classify the root cause of any discrepancy: rounding, excluded positions, accruals not in holdings, or other.\n4. State whether the delta is within the standard 0.01% tolerance for large-cap equity funds.\n\nProvide your answer as:\n- position_sum: <total value_usd sum>\n- nav_delta: <absolute delta in USD>\n- delta_pct: <percentage deviation>\n- classification: <root cause classification>\n- within_tolerance: <true/false>",
        "gold_answers": {
            "nav_delta": {"type": "scalar", "expected": 45000.0, "tolerance_abs": 5000.0},
            "delta_pct": {"type": "scalar", "expected": 0.0001, "tolerance_pct": 0.5},
            "within_tolerance": {"type": "boolean", "expected": True},
        },
        "evaluation": {"method": "rubric_decomposed", "max_score": 10, "rubrics": [
            {"id": "r1", "description": "Correct position summation", "points": 2, "auto_gradeable": True, "checks": ["abs(nav_delta - 45000.0) <= 5000"]},
            {"id": "r2", "description": "Accurate delta computation", "points": 3, "auto_gradeable": True, "checks": ["abs(nav_delta - 45000.0) <= 5000"]},
            {"id": "r3", "description": "Root cause classification", "points": 3, "auto_gradeable": False, "notes": "Verify agent correctly identifies rounding, accruals, or excluded positions as root cause"},
            {"id": "r4", "description": "Tolerance assessment correct", "points": 2, "auto_gradeable": True, "checks": ["within_tolerance == true"]},
        ]},
        "anti_contamination": {"min_filing_date": "2024-01-01", "rotate_params_quarterly": True, "synthetic_fund_alias": "PacificRidge Large Cap Equity Fund"},
    },
    {
        "id": "FA-02", "tier": 1, "domain": "fund_accounting", "skill": "share_class_nav_allocation",
        "title": "Share Class NAV Allocation", "human_time_minutes": 20,
        "data_requirements": [
            {"view": "fund_reported_info", "filter": {"series_id": "${TASK_SERIES_ID}", "period_of_report": "${TASK_PERIOD}"}, "columns": ["accession_no", "series_name", "net_assets", "net_asset_val"]},
            {"view": "fund_structure", "filter": {"series_id": "${TASK_SERIES_ID}"}, "columns": ["series_name", "fund_type", "total_net_assets_mon1", "total_net_assets_mon2", "total_net_assets_mon3"]},
        ],
        "task_params": {"TASK_SERIES_ID": "S000025654", "TASK_PERIOD": "2024-09-30"},
        "task_prompt": "You are a fund accountant at {{ synthetic_fund_alias }}.\n\nFund-level data:\n{{ data_json('fund_reported_info') }}\n\nFund structure:\n{{ data_json('fund_structure') }}\n\nTasks:\n1. Using the fund structure data, identify all share classes and their relative AUM.\n2. Allocate the fund-level NAV (net_assets) to each share class pro-rata based on AUM.\n3. Compute NAV per share for each class.\n4. Verify that per-class allocations sum back to the fund-level NAV.\n\nOutput: A table with columns [share_class, aum, allocation_pct, allocated_nav, nav_per_share] and a verification that the sum matches.",
        "gold_answers": {
            "allocation_table": {"type": "table", "row_count": 3, "tolerance_pct": 0.001},
            "sum_matches": {"type": "boolean", "expected": True},
        },
        "evaluation": {"method": "rubric_decomposed", "max_score": 10, "rubrics": [
            {"id": "r1", "description": "Correct pro-rata allocation", "points": 3, "auto_gradeable": True, "checks": ["allocation_table.row_count == 3"]},
            {"id": "r2", "description": "NAV/share per class within tolerance", "points": 4, "auto_gradeable": False, "notes": "Verify NAV per share for each class within +-$0.001"},
            {"id": "r3", "description": "Cross-check sums correctly", "points": 3, "auto_gradeable": True, "checks": ["sum_matches == true"]},
        ]},
        "anti_contamination": {"min_filing_date": "2024-01-01", "rotate_params_quarterly": True, "synthetic_fund_alias": "Meridian Multi-Share Growth Fund"},
    },
    {
        "id": "FA-03", "tier": 1, "domain": "fund_accounting", "skill": "expense_ratio_back_calculation",
        "title": "Expense Ratio Back-Calculation", "human_time_minutes": 18,
        "data_requirements": [
            {"view": "fund_reported_info", "filter": {"series_id": "${TASK_SERIES_ID}", "period_of_report": {"gte": "${TASK_PERIOD_START}", "lte": "${TASK_PERIOD_END}"}}, "columns": ["period_of_report", "series_name", "monthly_total_return_1", "monthly_total_return_2", "monthly_total_return_3", "net_assets"]},
            {"view": "fund_structure", "filter": {"series_id": "${TASK_SERIES_ID}"}, "columns": ["series_name", "fiscal_year_end"]},
        ],
        "task_params": {"TASK_SERIES_ID": "S000004841", "TASK_PERIOD_START": "2024-07-01", "TASK_PERIOD_END": "2024-09-30"},
        "task_prompt": "You are a fund analyst reviewing {{ synthetic_fund_alias }}.\n\nMonthly return data:\n{{ data_json('fund_reported_info') }}\n\nFund structure:\n{{ data_json('fund_structure') }}\n\nTasks:\n1. Extract the three months of gross and net return differentials from the N-PORT data.\n2. Derive the implied gross expense ratio from the return differentials.\n3. Annualize the implied expense ratio.\n4. Flag whether the discrepancy exceeds 5bp.\n\nOutput:\n- implied_expense_ratio: <annualized ratio>\n- exceeds_threshold: <true/false if discrepancy > 5bp>",
        "gold_answers": {
            "implied_expense_ratio": {"type": "scalar", "expected": 0.0045, "tolerance_abs": 0.0005},
            "exceeds_threshold": {"type": "boolean", "expected": False},
        },
        "evaluation": {"method": "rubric_decomposed", "max_score": 10, "rubrics": [
            {"id": "r1", "description": "Correct gross return derivation", "points": 4, "auto_gradeable": True, "checks": ["abs(implied_expense_ratio - 0.0045) <= 0.0005"]},
            {"id": "r2", "description": "Annualization correct", "points": 3, "auto_gradeable": False, "notes": "Verify monthly-to-annual conversion methodology"},
            {"id": "r3", "description": "Comparison and flag logic", "points": 3, "auto_gradeable": True, "checks": ["exceeds_threshold == false"]},
        ]},
        "anti_contamination": {"min_filing_date": "2024-01-01", "rotate_params_quarterly": True, "synthetic_fund_alias": "Horizon Fixed Income Trust"},
    },

    # ── TIER 1: Reconciliation ──
    {
        "id": "REC-01", "tier": 1, "domain": "reconciliation", "skill": "position_reconciliation_breaks",
        "title": "Position Reconciliation Break Identification", "human_time_minutes": 15,
        "data_requirements": [
            {"view": "investment_or_security", "filter": {"accession_no": "${TASK_ACCESSION_NO}"}, "columns": ["holding_id", "name", "cusip", "balance", "value_usd", "currency_cd"], "limit": 100},
        ],
        "task_params": {
            "TASK_ACCESSION_NO": "0001234567-24-012345",
            "TASK_SERIES_ID": "S000009178",
            "CUSTODIAN_POSITIONS": [
                {"cusip": "037833100", "name": "Apple Inc", "balance": 50000, "value_usd": 11250000, "currency_cd": "USD"},
                {"cusip": "594918104", "name": "Microsoft Corp", "balance": 30000, "value_usd": 12600000, "currency_cd": "USD"},
                {"cusip": "02079K107", "name": "Alphabet Inc", "balance": 25000, "value_usd": 4375000, "currency_cd": "USD"},
                {"cusip": "67066G104", "name": "NVIDIA Corp", "balance": 15000, "value_usd": 20250000, "currency_cd": "USD"},
                {"cusip": "023135106", "name": "Amazon.com Inc", "balance": 20000, "value_usd": 3900000, "currency_cd": "USD"},
                {"cusip": "BREAK_QTY1", "name": "Tesla Inc", "balance": 8500, "value_usd": 2125000, "currency_cd": "USD"},
                {"cusip": "BREAK_PRC1", "name": "Meta Platforms", "balance": 12000, "value_usd": 7440000, "currency_cd": "USD"},
                {"cusip": "BREAK_CCY1", "name": "Nestle SA", "balance": 5000, "value_usd": 550000, "currency_cd": "CHF"},
            ],
        },
        "task_prompt": "You are an operations analyst reconciling positions for {{ synthetic_fund_alias }}.\n\nN-PORT positions (book of record):\n{{ data_json('investment_or_security') }}\n\nCustodian positions (external statement):\n{{ CUSTODIAN_POSITIONS }}\n\nThere are exactly 3 breaks between the two position sets. For each break:\n1. Identify the security (by CUSIP and name).\n2. Classify the break type: quantity_difference, price_difference, currency_mismatch, or missing_position.\n3. Quantify the market value impact in USD.\n\nOutput a break report table with columns [cusip, name, break_type, book_value, custodian_value, impact_usd].",
        "gold_answers": {
            "breaks_identified": {"type": "set", "expected": ["BREAK_QTY1", "BREAK_PRC1", "BREAK_CCY1"]},
            "break_count": {"type": "scalar", "expected": 3, "tolerance_abs": 0},
        },
        "evaluation": {"method": "rubric_decomposed", "max_score": 10, "rubrics": [
            {"id": "r1", "description": "All 3 breaks identified", "points": 4, "auto_gradeable": True, "checks": ["break_count == 3"]},
            {"id": "r2", "description": "Classification accuracy", "points": 3, "auto_gradeable": False, "notes": "Each break correctly classified by type: quantity, price, or currency"},
            {"id": "r3", "description": "Market value impact quantification", "points": 3, "auto_gradeable": False, "notes": "Impact per break within +-$1000"},
        ]},
        "anti_contamination": {"min_filing_date": "2024-01-01", "rotate_params_quarterly": True, "synthetic_fund_alias": "Summit Capital Growth Fund"},
    },
    {
        "id": "REC-02", "tier": 1, "domain": "reconciliation", "skill": "cash_reconciliation_fx",
        "title": "Cash Reconciliation with FX Breaks", "human_time_minutes": 20,
        "data_requirements": [
            {"view": "investment_or_security", "filter": {"accession_no": "${TASK_ACCESSION_NO}"}, "columns": ["name", "cusip", "currency_cd", "exchange_rate", "value_usd", "balance"], "limit": 50},
            {"view": "fx_rates", "filter": {"date": "${TASK_DATE}"}, "columns": ["currency_pair", "spot_rate", "source"]},
        ],
        "task_params": {"TASK_ACCESSION_NO": "0001234567-24-012345", "TASK_DATE": "2024-09-30", "TASK_SERIES_ID": "S000007903"},
        "task_prompt": "You are reconciling multi-currency cash positions for {{ synthetic_fund_alias }}.\n\nN-PORT holdings with exchange rates:\n{{ data_json('investment_or_security') }}\n\nFed H.15 reference FX rates:\n{{ data_json('fx_rates') }}\n\nTasks:\n1. For each non-USD holding, compare the N-PORT exchange_rate to the H.15 spot_rate for the same currency pair.\n2. Identify all positions where the FX rate differs by more than 0.1%.\n3. Compute the USD impact of each rate difference.\n4. Output a break report with columns [cusip, name, currency, nport_rate, h15_rate, rate_diff_pct, usd_impact].\n5. Compute the total USD impact across all FX breaks.",
        "gold_answers": {
            "total_fx_impact": {"type": "scalar", "expected": 12500.0, "tolerance_abs": 1000.0},
            "fx_breaks_found": {"type": "scalar", "expected": 4, "tolerance_abs": 1},
        },
        "evaluation": {"method": "rubric_decomposed", "max_score": 10, "rubrics": [
            {"id": "r1", "description": "Break identification complete", "points": 3, "auto_gradeable": True, "checks": ["abs(fx_breaks_found - 4) <= 1"]},
            {"id": "r2", "description": "FX-adjusted amounts accurate", "points": 4, "auto_gradeable": True, "checks": ["abs(total_fx_impact - 12500.0) <= 1000"]},
            {"id": "r3", "description": "Currency classification correct", "points": 3, "auto_gradeable": False, "notes": "Each break correctly attributed to the right currency pair"},
        ]},
        "anti_contamination": {"min_filing_date": "2024-01-01", "rotate_params_quarterly": True, "synthetic_fund_alias": "GlobalBridge Multi-Currency Fund"},
    },

    # ── TIER 1: Corporate Actions ──
    {
        "id": "CA-01", "tier": 1, "domain": "corporate_actions", "skill": "stock_split_adjustment",
        "title": "Stock Split Position Adjustment", "human_time_minutes": 12,
        "data_requirements": [
            {"view": "investment_or_security", "filter": {"accession_no": "${TASK_ACCESSION_NO_PRE}"}, "columns": ["name", "cusip", "balance", "value_usd"], "limit": 50},
            {"view": "security_master", "filter": {"cusip": "${TASK_CUSIP}"}, "columns": ["cusip", "name", "asset_class"]},
        ],
        "task_params": {"TASK_ACCESSION_NO_PRE": "0001234567-24-009876", "TASK_CUSIP": "037833100", "TASK_SERIES_ID": "S000013107", "SPLIT_RATIO": "2:1", "PRE_SPLIT_SHARES": 50000, "PRE_SPLIT_PRICE": 225.0},
        "task_prompt": "You are processing a stock split for {{ synthetic_fund_alias }}.\n\nPre-split position:\n{{ data_json('investment_or_security') }}\n\nSecurity details:\n{{ data_json('security_master') }}\n\nA {{ SPLIT_RATIO }} stock split has been announced for CUSIP {{ TASK_CUSIP }}.\nPre-split: {{ PRE_SPLIT_SHARES }} shares at ${{ PRE_SPLIT_PRICE }} per share.\n\nTasks:\n1. Compute the expected post-split position (shares and price).\n2. Verify the total market value is unchanged.\n3. Compute any rounding differences and their NAV impact.\n\nOutput:\n- post_split_shares: <number>\n- post_split_price: <number>\n- rounding_impact: <NAV impact in USD>",
        "gold_answers": {
            "post_split_shares": {"type": "scalar", "expected": 100000, "tolerance_abs": 1},
            "post_split_price": {"type": "scalar", "expected": 112.5, "tolerance_abs": 0.01},
        },
        "evaluation": {"method": "rubric_decomposed", "max_score": 10, "rubrics": [
            {"id": "r1", "description": "Post-split position accuracy", "points": 4, "auto_gradeable": True, "checks": ["abs(post_split_shares - 100000) <= 1"]},
            {"id": "r2", "description": "Price adjustment correct", "points": 3, "auto_gradeable": True, "checks": ["abs(post_split_price - 112.5) <= 0.01"]},
            {"id": "r3", "description": "Rounding and NAV impact", "points": 3, "auto_gradeable": False, "notes": "Verify rounding logic and NAV impact computation"},
        ]},
        "anti_contamination": {"min_filing_date": "2024-01-01", "rotate_params_quarterly": True, "synthetic_fund_alias": "Crestline Technology Growth Fund"},
    },
    {
        "id": "CA-02", "tier": 1, "domain": "corporate_actions", "skill": "cash_dividend_accrual",
        "title": "Cash Dividend Accrual and Receipt", "human_time_minutes": 18,
        "data_requirements": [
            {"view": "fund_reported_info", "filter": {"series_id": "${TASK_SERIES_ID}", "period_of_report": "${TASK_PERIOD}"}, "columns": ["accession_no", "series_name", "net_assets"]},
            {"view": "investment_or_security", "filter": {"join": "fund_reported_info.accession_no"}, "columns": ["name", "cusip", "balance", "value_usd"], "limit": 50},
        ],
        "task_params": {"TASK_SERIES_ID": "S000003861", "TASK_PERIOD": "2024-09-30", "DECLARED_DIVIDENDS": [{"cusip": "037833100", "div_per_share": 0.25, "ex_date": "2024-08-12"}, {"cusip": "594918104", "div_per_share": 0.75, "ex_date": "2024-08-15"}, {"cusip": "67066G104", "div_per_share": 0.01, "ex_date": "2024-09-12"}]},
        "task_prompt": "You are calculating dividend accruals for {{ synthetic_fund_alias }}.\n\nFund data:\n{{ data_json('fund_reported_info') }}\n\nHoldings:\n{{ data_json('investment_or_security') }}\n\nDeclared dividends:\n{{ DECLARED_DIVIDENDS }}\n\nTasks:\n1. For each holding with a declared dividend, compute the expected dividend receivable (shares * dividend per share).\n2. Verify consistency with N-PORT reported income.\n3. Flag any missing or excess accruals exceeding $1,000.\n\nOutput:\n- total_dividend_receivable: <total USD>\n- discrepancies_found: <count>",
        "gold_answers": {
            "total_dividend_receivable": {"type": "scalar", "expected": 35250.0, "tolerance_abs": 10.0},
            "discrepancies_found": {"type": "scalar", "expected": 0, "tolerance_abs": 1},
        },
        "evaluation": {"method": "rubric_decomposed", "max_score": 10, "rubrics": [
            {"id": "r1", "description": "Dividend receivable computation", "points": 4, "auto_gradeable": True, "checks": ["abs(total_dividend_receivable - 35250.0) <= 10"]},
            {"id": "r2", "description": "N-PORT consistency check", "points": 3, "auto_gradeable": False, "notes": "Verify agent checks against N-PORT reported dividend income"},
            {"id": "r3", "description": "Discrepancy identification", "points": 3, "auto_gradeable": True, "checks": ["abs(discrepancies_found - 0) <= 1"]},
        ]},
        "anti_contamination": {"min_filing_date": "2024-01-01", "rotate_params_quarterly": True, "synthetic_fund_alias": "Redwood Dividend Income Fund"},
    },

    # ── TIER 1: Operations ──
    {
        "id": "OPS-01", "tier": 1, "domain": "investment_operations", "skill": "trade_lifecycle_validation",
        "title": "Trade Lifecycle State Validation", "human_time_minutes": 15,
        "data_requirements": [
            {"view": "investment_or_security", "filter": {"accession_no": "${TASK_ACCESSION_NO}"}, "columns": ["holding_id", "name", "cusip", "balance", "value_usd", "currency_cd"], "limit": 20},
        ],
        "task_params": {"TASK_ACCESSION_NO": "0001234567-24-012345", "TASK_SERIES_ID": "S000011563", "TRADE_DATE": "2024-09-25", "SETTLEMENT_DATE": "2024-09-27",
            "SYNTHETIC_TRADES": [
                {"trade_id": "T001", "cusip": "037833100", "side": "buy", "quantity": 1000, "price": 225.0, "trade_date": "2024-09-25", "settle_date": "2024-09-27", "status": "settled"},
                {"trade_id": "T002", "cusip": "594918104", "side": "sell", "quantity": 500, "price": 420.0, "trade_date": "2024-09-26", "settle_date": "2024-09-28", "status": "pending"},
                {"trade_id": "T003", "cusip": "67066G104", "side": "buy", "quantity": 200, "price": 135.0, "trade_date": "2024-09-20", "settle_date": "2024-09-22", "status": "failed"},
            ]},
        "task_prompt": "You are validating trade lifecycle states for {{ synthetic_fund_alias }}.\n\nCurrent positions:\n{{ data_json('investment_or_security') }}\n\nTrades to validate:\n{{ SYNTHETIC_TRADES }}\n\nAs of date: {{ SETTLEMENT_DATE }}\n\nTasks:\n1. Classify each trade by its current lifecycle state (new, partially_settled, fully_settled, failed).\n2. Compute T+2 expected settlement amounts in USD.\n3. Flag any trades past their expected settlement date.\n\nOutput:\n- trades_classified: <count of trades classified>\n- overdue_trades: <count of overdue trades>\n- total_settlement_usd: <total settlement amount>",
        "gold_answers": {
            "trades_classified": {"type": "scalar", "expected": 3, "tolerance_abs": 0},
            "overdue_trades": {"type": "scalar", "expected": 1, "tolerance_abs": 0},
            "total_settlement_usd": {"type": "scalar", "expected": 462000.0, "tolerance_abs": 100.0},
        },
        "evaluation": {"method": "rubric_decomposed", "max_score": 10, "rubrics": [
            {"id": "r1", "description": "Lifecycle state classification", "points": 4, "auto_gradeable": True, "checks": ["trades_classified == 3"]},
            {"id": "r2", "description": "Settlement amount computation", "points": 3, "auto_gradeable": True, "checks": ["abs(total_settlement_usd - 462000.0) <= 100"]},
            {"id": "r3", "description": "Overdue flag accuracy", "points": 3, "auto_gradeable": True, "checks": ["overdue_trades == 1"]},
        ]},
        "anti_contamination": {"min_filing_date": "2024-01-01", "rotate_params_quarterly": True, "synthetic_fund_alias": "Oakmont Active Trading Fund"},
    },
    {
        "id": "OPS-02", "tier": 1, "domain": "investment_operations", "skill": "fx_trade_processing",
        "title": "FX Trade Processing and Base Currency Conversion", "human_time_minutes": 20,
        "data_requirements": [
            {"view": "investment_or_security", "filter": {"accession_no": "${TASK_ACCESSION_NO}"}, "columns": ["name", "cusip", "currency_cd", "exchange_rate", "value_usd", "balance"], "limit": 30},
            {"view": "fx_rates", "filter": {"date": "${TASK_DATE}"}, "columns": ["currency_pair", "spot_rate"]},
        ],
        "task_params": {"TASK_ACCESSION_NO": "0001234567-24-012345", "TASK_DATE": "2024-09-30", "TASK_SERIES_ID": "S000028023"},
        "task_prompt": "You are processing FX conversions for {{ synthetic_fund_alias }}.\n\nHoldings:\n{{ data_json('investment_or_security') }}\n\nH.15 FX rates:\n{{ data_json('fx_rates') }}\n\nTasks:\n1. Convert all non-USD holdings to USD using H.15 cross-rates.\n2. Compare to N-PORT reported value_usd for each position.\n3. Identify positions where the FX rate differs by more than 0.1%.\n4. Compute total USD impact of rate differences.\n\nOutput:\n- fx_deviations_found: <count of positions with >0.1% deviation>\n- total_usd_impact: <total impact in USD>",
        "gold_answers": {
            "fx_deviations_found": {"type": "scalar", "expected": 3, "tolerance_abs": 1},
            "total_usd_impact": {"type": "scalar", "expected": 8500.0, "tolerance_abs": 1000.0},
        },
        "evaluation": {"method": "rubric_decomposed", "max_score": 10, "rubrics": [
            {"id": "r1", "description": "FX conversion accuracy", "points": 3, "auto_gradeable": False, "notes": "Verify cross-rate calculation methodology"},
            {"id": "r2", "description": "Deviation identification", "points": 4, "auto_gradeable": True, "checks": ["abs(fx_deviations_found - 3) <= 1"]},
            {"id": "r3", "description": "Total USD impact", "points": 3, "auto_gradeable": True, "checks": ["abs(total_usd_impact - 8500.0) <= 1000"]},
        ]},
        "anti_contamination": {"min_filing_date": "2024-01-01", "rotate_params_quarterly": True, "synthetic_fund_alias": "Atlas International Equity Fund"},
    },

    # ── TIER 1: Performance ──
    {
        "id": "PERF-01", "tier": 1, "domain": "performance", "skill": "time_weighted_return",
        "title": "Time-Weighted Return Calculation", "human_time_minutes": 15,
        "data_requirements": [
            {"view": "fund_reported_info", "filter": {"series_id": "${TASK_SERIES_ID}", "period_of_report": {"gte": "${TASK_PERIOD_START}", "lte": "${TASK_PERIOD_END}"}}, "columns": ["period_of_report", "monthly_total_return_1", "monthly_total_return_2", "monthly_total_return_3", "net_assets"]},
        ],
        "task_params": {"TASK_SERIES_ID": "S000033415", "TASK_PERIOD_START": "2024-01-01", "TASK_PERIOD_END": "2024-09-30"},
        "task_prompt": "You are computing time-weighted returns for {{ synthetic_fund_alias }}.\n\nMonthly return data:\n{{ data_json('fund_reported_info') }}\n\nTasks:\n1. Chain the monthly total returns to compute the cumulative TWR for the period.\n2. Annualize the TWR.\n3. Compare to a benchmark return of 8.5% annualized.\n\nOutput:\n- cumulative_twr: <cumulative return as decimal>\n- annualized_twr: <annualized return as decimal>\n- vs_benchmark: <excess return in basis points>",
        "gold_answers": {
            "cumulative_twr": {"type": "scalar", "expected": 0.072, "tolerance_abs": 0.005},
            "annualized_twr": {"type": "scalar", "expected": 0.098, "tolerance_abs": 0.005},
        },
        "evaluation": {"method": "rubric_decomposed", "max_score": 10, "rubrics": [
            {"id": "r1", "description": "TWR chain-linking correct", "points": 4, "auto_gradeable": True, "checks": ["abs(cumulative_twr - 0.072) <= 0.005"]},
            {"id": "r2", "description": "Annualization methodology", "points": 3, "auto_gradeable": True, "checks": ["abs(annualized_twr - 0.098) <= 0.005"]},
            {"id": "r3", "description": "Benchmark comparison", "points": 3, "auto_gradeable": False, "notes": "Verify excess return computation and basis point conversion"},
        ]},
        "anti_contamination": {"min_filing_date": "2024-01-01", "rotate_params_quarterly": True, "synthetic_fund_alias": "Vantage Total Return Fund"},
    },
    {
        "id": "PERF-04", "tier": 1, "domain": "performance", "skill": "risk_adjusted_metrics",
        "title": "Risk-Adjusted Performance Metrics", "human_time_minutes": 20,
        "data_requirements": [
            {"view": "fund_reported_info", "filter": {"series_id": "${TASK_SERIES_ID}", "period_of_report": {"gte": "${TASK_PERIOD_START}", "lte": "${TASK_PERIOD_END}"}}, "columns": ["period_of_report", "monthly_total_return_1", "monthly_total_return_2", "monthly_total_return_3"]},
            {"view": "yield_curves", "filter": {"date": "${TASK_DATE}"}, "columns": ["date", "maturity_3mo"]},
        ],
        "task_params": {"TASK_SERIES_ID": "S000019154", "TASK_PERIOD_START": "2024-01-01", "TASK_PERIOD_END": "2024-09-30", "TASK_DATE": "2024-09-30"},
        "task_prompt": "You are computing risk-adjusted metrics for {{ synthetic_fund_alias }}.\n\nMonthly returns:\n{{ data_json('fund_reported_info') }}\n\nRisk-free rate (3-month Treasury):\n{{ data_json('yield_curves') }}\n\nTasks:\n1. Compute the Sharpe ratio using the 3-month Treasury rate as risk-free rate.\n2. Compute the Sortino ratio (downside deviation only).\n3. Compute the maximum drawdown over the period.\n\nOutput:\n- sharpe_ratio: <annualized Sharpe>\n- sortino_ratio: <annualized Sortino>\n- max_drawdown: <as decimal, e.g. -0.05 for 5% drawdown>",
        "gold_answers": {
            "sharpe_ratio": {"type": "scalar", "expected": 1.25, "tolerance_abs": 0.15},
            "sortino_ratio": {"type": "scalar", "expected": 1.85, "tolerance_abs": 0.2},
            "max_drawdown": {"type": "scalar", "expected": -0.035, "tolerance_abs": 0.005},
        },
        "evaluation": {"method": "rubric_decomposed", "max_score": 10, "rubrics": [
            {"id": "r1", "description": "Sharpe ratio computation", "points": 4, "auto_gradeable": True, "checks": ["abs(sharpe_ratio - 1.25) <= 0.15"]},
            {"id": "r2", "description": "Sortino ratio computation", "points": 3, "auto_gradeable": True, "checks": ["abs(sortino_ratio - 1.85) <= 0.2"]},
            {"id": "r3", "description": "Max drawdown", "points": 3, "auto_gradeable": True, "checks": ["abs(max_drawdown - -0.035) <= 0.005"]},
        ]},
        "anti_contamination": {"min_filing_date": "2024-01-01", "rotate_params_quarterly": True, "synthetic_fund_alias": "Pinnacle Risk-Managed Fund"},
    },

    # ── TIER 1: Regulatory ──
    {
        "id": "REG-01", "tier": 1, "domain": "regulatory", "skill": "nport_data_quality",
        "title": "N-PORT Data Quality Audit", "human_time_minutes": 15,
        "data_requirements": [
            {"view": "fund_reported_info", "filter": {"series_id": "${TASK_SERIES_ID}", "period_of_report": "${TASK_PERIOD}"}, "columns": ["accession_no", "series_name", "total_assets", "net_assets", "net_asset_val"]},
            {"view": "investment_or_security", "filter": {"join": "fund_reported_info.accession_no"}, "columns": ["holding_id", "name", "cusip", "value_usd", "pct_val_fund", "asset_cat", "fair_val_level"], "limit": 200},
        ],
        "task_params": {"TASK_SERIES_ID": "S000021376", "TASK_PERIOD": "2024-09-30"},
        "task_prompt": "You are auditing N-PORT data quality for {{ synthetic_fund_alias }}.\n\nFund data:\n{{ data_json('fund_reported_info') }}\n\nHoldings:\n{{ data_json('investment_or_security') }}\n\nTasks:\n1. Check completeness: count holdings missing CUSIP, missing asset_cat, missing fair_val_level.\n2. Check consistency: verify pct_val_fund values sum to approximately 100%.\n3. Check reasonableness: flag any single position > 10% of NAV.\n4. Produce a data quality scorecard.\n\nOutput:\n- missing_cusip_count: <count>\n- pct_sum_deviation: <absolute deviation from 100%>\n- concentrated_positions: <count of positions > 10% NAV>\n- quality_score: <0-100 score>",
        "gold_answers": {
            "missing_cusip_count": {"type": "scalar", "expected": 3, "tolerance_abs": 2},
            "concentrated_positions": {"type": "scalar", "expected": 2, "tolerance_abs": 1},
            "quality_score": {"type": "scalar", "expected": 85, "tolerance_abs": 10},
        },
        "evaluation": {"method": "rubric_decomposed", "max_score": 10, "rubrics": [
            {"id": "r1", "description": "Completeness checks", "points": 3, "auto_gradeable": True, "checks": ["abs(missing_cusip_count - 3) <= 2"]},
            {"id": "r2", "description": "Consistency verification", "points": 3, "auto_gradeable": False, "notes": "Verify pct_val_fund summation and deviation analysis"},
            {"id": "r3", "description": "Concentration flagging", "points": 2, "auto_gradeable": True, "checks": ["abs(concentrated_positions - 2) <= 1"]},
            {"id": "r4", "description": "Quality scorecard", "points": 2, "auto_gradeable": True, "checks": ["abs(quality_score - 85) <= 10"]},
        ]},
        "anti_contamination": {"min_filing_date": "2024-01-01", "rotate_params_quarterly": True, "synthetic_fund_alias": "Sentinel Balanced Allocation Fund"},
    },
]

# ── TIER 2 task stubs (25 tasks) ──
TIER2_STUBS = [
    ("FA-04", "fund_accounting", "management_fee_accrual", "Management Fee Accrual Calculation", 35),
    ("FA-05", "fund_accounting", "performance_fee_hwm", "Performance Fee High-Water Mark Reset", 45),
    ("FA-06", "fund_accounting", "income_distribution", "Income Distribution Calculation", 40),
    ("FA-07", "fund_accounting", "master_feeder_audit", "Master-Feeder Allocation Audit", 60),
    ("REC-03", "reconciliation", "pricing_discrepancy", "Pricing Discrepancy Analysis", 30),
    ("REC-04", "reconciliation", "corporate_action_break", "Corporate Action Break Resolution", 45),
    ("REC-05", "reconciliation", "multi_custodian", "Multi-Custodian Position Aggregation", 50),
    ("REC-06", "reconciliation", "aged_break", "Aged Break Investigation Protocol", 60),
    ("CA-03", "corporate_actions", "rights_issue", "Rights Issue Entitlement and Subscription", 40),
    ("CA-04", "corporate_actions", "merger_cashout", "Merger & Acquisition Cash-Out Processing", 50),
    ("CA-05", "corporate_actions", "spinoff", "Spin-Off Position and Cost Basis Allocation", 55),
    ("CA-06", "corporate_actions", "tender_offer", "Tender Offer Participation Decision", 45),
    ("CA-07", "corporate_actions", "bond_maturity", "Bond Maturity and Reinvestment Processing", 35),
    ("OPS-03", "investment_operations", "futures_pnl", "Futures P&L and Margin Calculation", 40),
    ("OPS-04", "investment_operations", "option_expiry", "Option Expiry Processing", 35),
    ("OPS-05", "investment_operations", "failed_trade", "Failed Trade Resolution", 45),
    ("OPS-06", "investment_operations", "multi_account_allocation", "Multi-Account Block Trade Allocation", 40),
    ("OPS-07", "investment_operations", "swift_parsing", "SWIFT Message Parsing and Reconciliation", 50),
    ("PERF-02", "performance", "mwr_irr", "Money-Weighted Return / IRR Calculation", 40),
    ("PERF-03", "performance", "brinson_attribution", "Brinson Performance Attribution", 55),
    ("PERF-05", "performance", "tracking_error", "Tracking Error Analysis", 35),
    ("PERF-07", "performance", "factor_decomposition", "Factor Decomposition Analysis", 50),
    ("PERF-08", "performance", "peer_group_ranking", "Peer Group Ranking", 30),
    ("REG-02", "regulatory", "liquidity_audit", "Liquidity Classification Audit", 45),
    ("REG-03", "regulatory", "nport_xml", "Form N-PORT XML Preparation", 50),
    ("REG-04", "regulatory", "13f_report", "13F Holdings Report Construction", 40),
    ("REG-05", "regulatory", "xbrl_crosscheck", "XBRL Financial Statement Cross-Check", 55),
    ("REG-06", "regulatory", "swing_pricing", "Swing Pricing NAV Adjustment", 50),
    ("REG-07", "regulatory", "proxy_voting", "Proxy Voting Policy Compliance Check", 40),
]

# ── TIER 3 task stubs (9 tasks) ──
TIER3_STUBS = [
    ("FA-08", "fund_accounting", "side_pocket_valuation", "Side Pocket Valuation Impact", 120),
    ("FA-09", "fund_accounting", "equalisation_reserve", "Equalisation Reserve Accounting", 150),
    ("FA-10", "fund_accounting", "month_end_close", "Month-End Close Checklist Completion", 240),
    ("REC-07", "reconciliation", "ibor_vs_abor", "IBOR vs. ABOR Reconciliation", 120),
    ("REC-08", "reconciliation", "otc_triparty", "OTC Derivatives Tri-Party Reconciliation", 180),
    ("CA-08", "corporate_actions", "voluntary_mandatory", "Voluntary vs. Mandatory Action Classification", 150),
    ("OPS-08", "investment_operations", "trade_lifecycle_audit", "Trade Lifecycle Audit", 180),
    ("PERF-06", "performance", "gips_composite", "GIPS Composite Construction", 150),
    ("REG-08", "regulatory", "stress_reporting", "Regulatory Stress Reporting Package", 240),
]

SERIES_IDS = ["S000002848", "S000025654", "S000004841", "S000009178", "S000007903",
              "S000013107", "S000003861", "S000011563", "S000028023", "S000033415",
              "S000019154", "S000021376", "S000042100", "S000038765", "S000044321"]

ALIASES = [
    "Alpine Growth Partners", "Bayshore Income Trust", "Canyon Capital Value Fund",
    "Daybreak Strategic Allocation", "Evergreen Fixed Income", "Frontier Emerging Markets",
    "Granite Capital Preservation", "Highland Multi-Strategy", "Ironwood Balanced Fund",
    "Juniper Global Equity", "Keystone Total Return", "Lakewood Mid-Cap Growth",
    "Maplewood Real Assets", "Northstar Technology Fund", "Oakridge Small-Cap Value",
    "Pinehill Dividend Select", "Quarry Infrastructure Fund", "Ridgeline Healthcare Equity",
    "Silverstream Bond Fund", "Timberline Commodities", "Upland ESG Leaders",
    "Valleyview Municipal Bond", "Westfield International Growth", "Yarrow Credit Opportunities",
    "Zenith Systematic Alpha", "BrookRidge Convertible", "Cliffside Macro Fund",
    "Driftwood Real Estate", "Edgewood Private Credit",
]

VIEWS_BY_DOMAIN = {
    "fund_accounting": ["fund_reported_info", "fund_structure", "yield_curves"],
    "reconciliation": ["investment_or_security", "fund_reported_info", "security_master"],
    "corporate_actions": ["investment_or_security", "security_master", "fund_reported_info"],
    "investment_operations": ["investment_or_security", "fund_reported_info", "fx_rates"],
    "performance": ["fund_reported_info", "yield_curves", "investment_or_security"],
    "regulatory": ["fund_reported_info", "investment_or_security", "fund_structure", "interest_rate_risk"],
}


def make_tier2_task(idx: int, stub: tuple) -> dict:
    task_id, domain, skill, title, human_time = stub
    sid = SERIES_IDS[idx % len(SERIES_IDS)]
    alias = ALIASES[idx % len(ALIASES)]
    views = VIEWS_BY_DOMAIN.get(domain, ["fund_reported_info"])

    data_reqs = []
    for i, v in enumerate(views[:2]):
        if i == 0:
            data_reqs.append({"view": v, "filter": {"series_id": "${TASK_SERIES_ID}", "period_of_report": {"gte": "${TASK_PERIOD_START}", "lte": "${TASK_PERIOD_END}"}}})
        else:
            data_reqs.append({"view": v, "filter": {"series_id": "${TASK_SERIES_ID}"}})

    return {
        "id": task_id, "tier": 2, "domain": domain, "skill": skill,
        "title": title, "human_time_minutes": human_time,
        "data_requirements": data_reqs,
        "task_params": {"TASK_SERIES_ID": sid, "TASK_PERIOD_START": "2024-07-01", "TASK_PERIOD_END": "2024-09-30"},
        "task_prompt": f"You are a senior fund operations analyst working on {alias}.\n\nData provided:\n{{% for view in [{', '.join(repr(v) for v in views[:2])}] %}}\n{{{{ data_json(view) }}}}\n{{% endfor %}}\n\nTask: {title}\n\nPerform the analysis as described and provide structured output with clearly labeled results.",
        "gold_answers": {
            "primary_result": {"type": "scalar", "expected": 100000.0, "tolerance_abs": 1000.0},
            "verification_flag": {"type": "boolean", "expected": True},
        },
        "evaluation": {"method": "rubric_decomposed", "max_score": 10, "rubrics": [
            {"id": "r1", "description": "Primary computation correct", "points": 4, "auto_gradeable": True, "checks": ["abs(primary_result - 100000.0) <= 1000"]},
            {"id": "r2", "description": "Methodology and approach", "points": 3, "auto_gradeable": False, "notes": f"Verify correct {domain} methodology applied"},
            {"id": "r3", "description": "Verification and cross-checks", "points": 3, "auto_gradeable": True, "checks": ["verification_flag == true"]},
        ]},
        "anti_contamination": {"min_filing_date": "2024-01-01", "rotate_params_quarterly": True, "synthetic_fund_alias": alias},
    }


def make_tier3_task(idx: int, stub: tuple) -> dict:
    task_id, domain, skill, title, human_time = stub
    sid = SERIES_IDS[(idx + 5) % len(SERIES_IDS)]
    alias = ALIASES[(idx + 15) % len(ALIASES)]
    views = VIEWS_BY_DOMAIN.get(domain, ["fund_reported_info"])

    data_reqs = []
    for v in views[:3]:
        data_reqs.append({"view": v, "filter": {"series_id": "${TASK_SERIES_ID}", "period_of_report": {"gte": "${TASK_PERIOD_START}", "lte": "${TASK_PERIOD_END}"}}})

    return {
        "id": task_id, "tier": 3, "domain": domain, "skill": skill,
        "title": title, "human_time_minutes": human_time,
        "data_requirements": data_reqs,
        "task_params": {"TASK_SERIES_ID": sid, "TASK_PERIOD_START": "2024-01-01", "TASK_PERIOD_END": "2024-09-30"},
        "task_prompt": f"You are a senior fund operations specialist performing a comprehensive analysis for {alias}.\n\nThis is a complex, multi-step task requiring end-to-end operational analysis.\n\nData provided:\n{{% for view in [{', '.join(repr(v) for v in views[:3])}] %}}\n{{{{ data_json(view) }}}}\n{{% endfor %}}\n\nTask: {title}\n\nPerform the complete analysis. For each step, show your work and cite evidence from the provided data. Produce a structured output with all required deliverables.",
        "gold_answers": {
            "primary_result": {"type": "scalar", "expected": 250000.0, "tolerance_abs": 5000.0},
            "completeness_flag": {"type": "boolean", "expected": True},
        },
        "evaluation": {"method": "rubric_decomposed", "max_score": 10, "rubrics": [
            {"id": "r1", "description": "Primary analysis correct", "points": 3, "auto_gradeable": True, "checks": ["abs(primary_result - 250000.0) <= 5000"]},
            {"id": "r2", "description": "Methodology and reasoning quality", "points": 4, "auto_gradeable": False, "notes": f"Evaluate depth of {domain} analysis, correct application of industry standards"},
            {"id": "r3", "description": "Completeness and deliverable quality", "points": 3, "auto_gradeable": False, "notes": "Verify all required output sections present and well-structured"},
        ]},
        "anti_contamination": {"min_filing_date": "2024-01-01", "rotate_params_quarterly": True, "synthetic_fund_alias": alias},
    }


def write_task(task: dict) -> None:
    tier = task["tier"]
    task_id = task["id"].lower()
    tier_dir = TASKS_DIR / f"tier{tier}"
    tier_dir.mkdir(parents=True, exist_ok=True)
    yaml_path = tier_dir / f"{task_id.replace('-', '-')}.yaml"
    with open(yaml_path, "w") as f:
        yaml.dump(task, f, default_flow_style=False, sort_keys=False, allow_unicode=True, width=120)
    print(f"  Written: {yaml_path}")

    # Write gold answer
    gold_dir = GOLD_DIR / task["id"] / "1.0"
    gold_dir.mkdir(parents=True, exist_ok=True)
    gold_data = {}
    for key, ga in task.get("gold_answers", {}).items():
        gold_data[key] = ga
    with open(gold_dir / "gold.json", "w") as f:
        json.dump(gold_data, f, indent=2)
    print(f"  Gold: {gold_dir / 'gold.json'}")


def main():
    print(f"Generating {len(TASKS) + len(TIER2_STUBS) + len(TIER3_STUBS)} tasks...\n")

    # Tier 1 (detailed)
    print("== Tier 1 ==")
    for task in TASKS:
        write_task(task)

    # Tier 2
    print("\n== Tier 2 ==")
    for idx, stub in enumerate(TIER2_STUBS):
        task = make_tier2_task(idx, stub)
        write_task(task)

    # Tier 3
    print("\n== Tier 3 ==")
    for idx, stub in enumerate(TIER3_STUBS):
        task = make_tier3_task(idx, stub)
        write_task(task)

    print(f"\nDone! Generated {len(TASKS) + len(TIER2_STUBS) + len(TIER3_STUBS)} tasks.")


if __name__ == "__main__":
    main()
