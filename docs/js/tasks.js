/* ============================================
   FundBench — Task Data & Explorer
   ============================================ */

(function () {
  'use strict';

  /* ---------- Domain metadata ---------- */
  const DOMAINS = {
    fund_accounting:        { code: 'FA',   label: 'Fund Accounting',        color: '#00b4d8', cssClass: 'fa'   },
    reconciliation:         { code: 'REC',  label: 'Reconciliation',         color: '#7c3aed', cssClass: 'rec'  },
    corporate_actions:      { code: 'CA',   label: 'Corporate Actions',      color: '#f59e0b', cssClass: 'ca'   },
    investment_operations:  { code: 'OPS',  label: 'Investment Operations',  color: '#10b981', cssClass: 'ops'  },
    performance:            { code: 'PERF', label: 'Performance',            color: '#ef4444', cssClass: 'perf' },
    regulatory:             { code: 'REG',  label: 'Regulatory',             color: '#6366f1', cssClass: 'reg'  },
  };

  /* ---------- Full task catalog ---------- */
  const TASKS = [
    // ---- Fund Accounting (10) ----
    { id:'FA-01', tier:1, domain:'fund_accounting', skill:'nav_cross_verification', title:'NAV Cross-Verification from N-PORT Filing', humanTimeMinutes:15, dataViews:['fund_reported_info','investment_or_security'], goldAnswerTypes:{nav_delta:'scalar',delta_pct:'scalar',within_tolerance:'boolean'}, rubrics:[{id:'r1',description:'Correct position summation',points:2,autoGradeable:true},{id:'r2',description:'Accurate delta computation',points:3,autoGradeable:true},{id:'r3',description:'Root cause classification',points:3,autoGradeable:false},{id:'r4',description:'Tolerance assessment correct',points:2,autoGradeable:true}], maxScore:10, fundAlias:'PacificRidge Large Cap Equity Fund' },
    { id:'FA-02', tier:1, domain:'fund_accounting', skill:'share_class_nav_allocation', title:'Share Class NAV Allocation', humanTimeMinutes:20, dataViews:['fund_reported_info','fund_structure'], goldAnswerTypes:{allocation_table:'table',sum_matches:'boolean'}, rubrics:[{id:'r1',description:'Correct pro-rata allocation',points:3,autoGradeable:true},{id:'r2',description:'NAV/share per class within tolerance',points:4,autoGradeable:false},{id:'r3',description:'Cross-check sums correctly',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Meridian Multi-Share Growth Fund' },
    { id:'FA-03', tier:1, domain:'fund_accounting', skill:'expense_ratio_back_calculation', title:'Expense Ratio Back-Calculation', humanTimeMinutes:18, dataViews:['fund_reported_info','fund_structure'], goldAnswerTypes:{implied_expense_ratio:'scalar',exceeds_threshold:'boolean'}, rubrics:[{id:'r1',description:'Correct gross return derivation',points:4,autoGradeable:true},{id:'r2',description:'Annualization correct',points:3,autoGradeable:false},{id:'r3',description:'Comparison and flag logic',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Horizon Fixed Income Trust' },
    { id:'FA-04', tier:2, domain:'fund_accounting', skill:'management_fee_accrual', title:'Management Fee Accrual Calculation', humanTimeMinutes:35, dataViews:['fund_reported_info','fund_structure'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Alpine Growth Partners' },
    { id:'FA-05', tier:2, domain:'fund_accounting', skill:'performance_fee_hwm', title:'Performance Fee High-Water Mark Reset', humanTimeMinutes:45, dataViews:['fund_reported_info','fund_structure'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Bayshore Income Trust' },
    { id:'FA-06', tier:2, domain:'fund_accounting', skill:'income_distribution', title:'Income Distribution Calculation', humanTimeMinutes:40, dataViews:['fund_reported_info','fund_structure'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Canyon Capital Value Fund' },
    { id:'FA-07', tier:2, domain:'fund_accounting', skill:'master_feeder_audit', title:'Master-Feeder Allocation Audit', humanTimeMinutes:60, dataViews:['fund_reported_info','fund_structure'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Daybreak Strategic Allocation' },
    { id:'FA-08', tier:3, domain:'fund_accounting', skill:'side_pocket_valuation', title:'Side Pocket Valuation Impact', humanTimeMinutes:120, dataViews:['fund_reported_info','fund_structure','yield_curves'], goldAnswerTypes:{primary_result:'scalar',completeness_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary analysis correct',points:3,autoGradeable:true},{id:'r2',description:'Methodology and reasoning quality',points:4,autoGradeable:false},{id:'r3',description:'Completeness and deliverable quality',points:3,autoGradeable:false}], maxScore:10, fundAlias:'Pinehill Dividend Select' },
    { id:'FA-09', tier:3, domain:'fund_accounting', skill:'equalisation_reserve', title:'Equalisation Reserve Accounting', humanTimeMinutes:150, dataViews:['fund_reported_info','fund_structure','yield_curves'], goldAnswerTypes:{primary_result:'scalar',completeness_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary analysis correct',points:3,autoGradeable:true},{id:'r2',description:'Methodology and reasoning quality',points:4,autoGradeable:false},{id:'r3',description:'Completeness and deliverable quality',points:3,autoGradeable:false}], maxScore:10, fundAlias:'Quarry Infrastructure Fund' },
    { id:'FA-10', tier:3, domain:'fund_accounting', skill:'month_end_close', title:'Month-End Close Checklist Completion', humanTimeMinutes:240, dataViews:['fund_reported_info','fund_structure','yield_curves'], goldAnswerTypes:{primary_result:'scalar',completeness_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary analysis correct',points:3,autoGradeable:true},{id:'r2',description:'Methodology and reasoning quality',points:4,autoGradeable:false},{id:'r3',description:'Completeness and deliverable quality',points:3,autoGradeable:false}], maxScore:10, fundAlias:'Ridgeline Healthcare Equity' },

    // ---- Corporate Actions (8) ----
    { id:'CA-01', tier:1, domain:'corporate_actions', skill:'stock_split_adjustment', title:'Stock Split Position Adjustment', humanTimeMinutes:12, dataViews:['investment_or_security','security_master'], goldAnswerTypes:{post_split_shares:'scalar',post_split_price:'scalar',rounding_impact:'scalar'}, rubrics:[{id:'r1',description:'Post-split position accuracy',points:4,autoGradeable:true},{id:'r2',description:'Price adjustment correct',points:3,autoGradeable:true},{id:'r3',description:'Rounding and NAV impact',points:3,autoGradeable:false}], maxScore:10, fundAlias:'Crestline Technology Growth Fund' },
    { id:'CA-02', tier:1, domain:'corporate_actions', skill:'cash_dividend_accrual', title:'Cash Dividend Accrual and Receipt', humanTimeMinutes:18, dataViews:['fund_reported_info','investment_or_security'], goldAnswerTypes:{total_dividend_receivable:'scalar',discrepancies_found:'scalar'}, rubrics:[{id:'r1',description:'Dividend receivable computation',points:4,autoGradeable:true},{id:'r2',description:'N-PORT consistency check',points:3,autoGradeable:false},{id:'r3',description:'Discrepancy identification',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Redwood Dividend Income Fund' },
    { id:'CA-03', tier:2, domain:'corporate_actions', skill:'rights_issue', title:'Rights Issue Entitlement and Subscription', humanTimeMinutes:40, dataViews:['investment_or_security','security_master'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Ironwood Balanced Fund' },
    { id:'CA-04', tier:2, domain:'corporate_actions', skill:'merger_cashout', title:'Merger & Acquisition Cash-Out Processing', humanTimeMinutes:50, dataViews:['investment_or_security','security_master'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Juniper Global Equity' },
    { id:'CA-05', tier:2, domain:'corporate_actions', skill:'spinoff', title:'Spin-Off Position and Cost Basis Allocation', humanTimeMinutes:55, dataViews:['investment_or_security','security_master'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Keystone Total Return' },
    { id:'CA-06', tier:2, domain:'corporate_actions', skill:'tender_offer', title:'Tender Offer Participation Decision', humanTimeMinutes:45, dataViews:['investment_or_security','security_master'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Lakewood Mid-Cap Growth' },
    { id:'CA-07', tier:2, domain:'corporate_actions', skill:'bond_maturity', title:'Bond Maturity and Reinvestment Processing', humanTimeMinutes:35, dataViews:['investment_or_security','security_master'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Maplewood Real Assets' },
    { id:'CA-08', tier:3, domain:'corporate_actions', skill:'voluntary_mandatory', title:'Voluntary vs. Mandatory Action Classification', humanTimeMinutes:150, dataViews:['investment_or_security','security_master','fund_reported_info'], goldAnswerTypes:{primary_result:'scalar',completeness_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary analysis correct',points:3,autoGradeable:true},{id:'r2',description:'Methodology and reasoning quality',points:4,autoGradeable:false},{id:'r3',description:'Completeness and deliverable quality',points:3,autoGradeable:false}], maxScore:10, fundAlias:'Upland ESG Leaders' },

    // ---- Investment Operations (8) ----
    { id:'OPS-01', tier:1, domain:'investment_operations', skill:'trade_lifecycle_validation', title:'Trade Lifecycle State Validation', humanTimeMinutes:15, dataViews:['investment_or_security'], goldAnswerTypes:{trades_classified:'scalar',overdue_trades:'scalar',total_settlement_usd:'scalar'}, rubrics:[{id:'r1',description:'Lifecycle state classification',points:4,autoGradeable:true},{id:'r2',description:'Settlement amount computation',points:3,autoGradeable:true},{id:'r3',description:'Overdue flag accuracy',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Oakmont Active Trading Fund' },
    { id:'OPS-02', tier:1, domain:'investment_operations', skill:'fx_trade_processing', title:'FX Trade Processing and Base Currency Conversion', humanTimeMinutes:20, dataViews:['investment_or_security','fx_rates'], goldAnswerTypes:{fx_deviations_found:'scalar',total_usd_impact:'scalar'}, rubrics:[{id:'r1',description:'FX conversion accuracy',points:3,autoGradeable:false},{id:'r2',description:'Deviation identification',points:4,autoGradeable:true},{id:'r3',description:'Total USD impact',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Atlas International Equity Fund' },
    { id:'OPS-03', tier:2, domain:'investment_operations', skill:'futures_pnl', title:'Futures P&L and Margin Calculation', humanTimeMinutes:40, dataViews:['investment_or_security','fund_reported_info'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Northstar Technology Fund' },
    { id:'OPS-04', tier:2, domain:'investment_operations', skill:'option_expiry', title:'Option Expiry Processing', humanTimeMinutes:35, dataViews:['investment_or_security','fund_reported_info'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Oakridge Small-Cap Value' },
    { id:'OPS-05', tier:2, domain:'investment_operations', skill:'failed_trade', title:'Failed Trade Resolution', humanTimeMinutes:45, dataViews:['investment_or_security','fund_reported_info'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Pinehill Dividend Select' },
    { id:'OPS-06', tier:2, domain:'investment_operations', skill:'multi_account_allocation', title:'Multi-Account Block Trade Allocation', humanTimeMinutes:40, dataViews:['investment_or_security','fund_reported_info'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Quarry Infrastructure Fund' },
    { id:'OPS-07', tier:2, domain:'investment_operations', skill:'swift_parsing', title:'SWIFT Message Parsing and Reconciliation', humanTimeMinutes:50, dataViews:['investment_or_security','fund_reported_info'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Ridgeline Healthcare Equity' },
    { id:'OPS-08', tier:3, domain:'investment_operations', skill:'trade_lifecycle_audit', title:'Trade Lifecycle Audit', humanTimeMinutes:180, dataViews:['investment_or_security','fund_reported_info','fx_rates'], goldAnswerTypes:{primary_result:'scalar',completeness_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary analysis correct',points:3,autoGradeable:true},{id:'r2',description:'Methodology and reasoning quality',points:4,autoGradeable:false},{id:'r3',description:'Completeness and deliverable quality',points:3,autoGradeable:false}], maxScore:10, fundAlias:'Valleyview Municipal Bond' },

    // ---- Reconciliation (8) ----
    { id:'REC-01', tier:1, domain:'reconciliation', skill:'position_reconciliation_breaks', title:'Position Reconciliation Break Identification', humanTimeMinutes:15, dataViews:['investment_or_security'], goldAnswerTypes:{breaks_identified:'set',break_count:'scalar'}, rubrics:[{id:'r1',description:'All 3 breaks identified',points:4,autoGradeable:true},{id:'r2',description:'Classification accuracy',points:3,autoGradeable:false},{id:'r3',description:'Market value impact quantification',points:3,autoGradeable:false}], maxScore:10, fundAlias:'Summit Capital Growth Fund' },
    { id:'REC-02', tier:1, domain:'reconciliation', skill:'cash_reconciliation_fx', title:'Cash Reconciliation with FX Breaks', humanTimeMinutes:20, dataViews:['investment_or_security','fx_rates'], goldAnswerTypes:{total_fx_impact:'scalar',fx_breaks_found:'scalar'}, rubrics:[{id:'r1',description:'Break identification complete',points:3,autoGradeable:true},{id:'r2',description:'FX-adjusted amounts accurate',points:4,autoGradeable:true},{id:'r3',description:'Currency classification correct',points:3,autoGradeable:false}], maxScore:10, fundAlias:'GlobalBridge Multi-Currency Fund' },
    { id:'REC-03', tier:2, domain:'reconciliation', skill:'pricing_discrepancy', title:'Pricing Discrepancy Analysis', humanTimeMinutes:30, dataViews:['investment_or_security','fund_reported_info'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Evergreen Fixed Income' },
    { id:'REC-04', tier:2, domain:'reconciliation', skill:'corporate_action_break', title:'Corporate Action Break Resolution', humanTimeMinutes:45, dataViews:['investment_or_security','fund_reported_info'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Frontier Emerging Markets' },
    { id:'REC-05', tier:2, domain:'reconciliation', skill:'multi_custodian', title:'Multi-Custodian Position Aggregation', humanTimeMinutes:50, dataViews:['investment_or_security','fund_reported_info'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Granite Capital Preservation' },
    { id:'REC-06', tier:2, domain:'reconciliation', skill:'aged_break', title:'Aged Break Investigation Protocol', humanTimeMinutes:60, dataViews:['investment_or_security','fund_reported_info'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Highland Multi-Strategy' },
    { id:'REC-07', tier:3, domain:'reconciliation', skill:'ibor_vs_abor', title:'IBOR vs. ABOR Reconciliation', humanTimeMinutes:120, dataViews:['investment_or_security','fund_reported_info','security_master'], goldAnswerTypes:{primary_result:'scalar',completeness_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary analysis correct',points:3,autoGradeable:true},{id:'r2',description:'Methodology and reasoning quality',points:4,autoGradeable:false},{id:'r3',description:'Completeness and deliverable quality',points:3,autoGradeable:false}], maxScore:10, fundAlias:'Silverstream Bond Fund' },
    { id:'REC-08', tier:3, domain:'reconciliation', skill:'otc_triparty', title:'OTC Derivatives Tri-Party Reconciliation', humanTimeMinutes:180, dataViews:['investment_or_security','fund_reported_info','security_master'], goldAnswerTypes:{primary_result:'scalar',completeness_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary analysis correct',points:3,autoGradeable:true},{id:'r2',description:'Methodology and reasoning quality',points:4,autoGradeable:false},{id:'r3',description:'Completeness and deliverable quality',points:3,autoGradeable:false}], maxScore:10, fundAlias:'Timberline Commodities' },

    // ---- Performance (8) ----
    { id:'PERF-01', tier:1, domain:'performance', skill:'time_weighted_return', title:'Time-Weighted Return Calculation', humanTimeMinutes:15, dataViews:['fund_reported_info'], goldAnswerTypes:{cumulative_twr:'scalar',annualized_twr:'scalar',vs_benchmark:'scalar'}, rubrics:[{id:'r1',description:'TWR chain-linking correct',points:4,autoGradeable:true},{id:'r2',description:'Annualization methodology',points:3,autoGradeable:true},{id:'r3',description:'Benchmark comparison',points:3,autoGradeable:false}], maxScore:10, fundAlias:'Vantage Total Return Fund' },
    { id:'PERF-02', tier:2, domain:'performance', skill:'mwr_irr', title:'Money-Weighted Return / IRR Calculation', humanTimeMinutes:40, dataViews:['fund_reported_info','yield_curves'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Silverstream Bond Fund' },
    { id:'PERF-03', tier:2, domain:'performance', skill:'brinson_attribution', title:'Brinson Performance Attribution', humanTimeMinutes:55, dataViews:['fund_reported_info','yield_curves'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Timberline Commodities' },
    { id:'PERF-04', tier:1, domain:'performance', skill:'risk_adjusted_metrics', title:'Risk-Adjusted Performance Metrics', humanTimeMinutes:20, dataViews:['fund_reported_info','yield_curves'], goldAnswerTypes:{sharpe_ratio:'scalar',sortino_ratio:'scalar',max_drawdown:'scalar'}, rubrics:[{id:'r1',description:'Sharpe ratio computation',points:4,autoGradeable:true},{id:'r2',description:'Sortino ratio computation',points:3,autoGradeable:true},{id:'r3',description:'Max drawdown',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Pinnacle Risk-Managed Fund' },
    { id:'PERF-05', tier:2, domain:'performance', skill:'tracking_error', title:'Tracking Error Analysis', humanTimeMinutes:35, dataViews:['fund_reported_info','yield_curves'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Upland ESG Leaders' },
    { id:'PERF-06', tier:3, domain:'performance', skill:'gips_composite', title:'GIPS Composite Construction', humanTimeMinutes:150, dataViews:['fund_reported_info','yield_curves','investment_or_security'], goldAnswerTypes:{primary_result:'scalar',completeness_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary analysis correct',points:3,autoGradeable:true},{id:'r2',description:'Methodology and reasoning quality',points:4,autoGradeable:false},{id:'r3',description:'Completeness and deliverable quality',points:3,autoGradeable:false}], maxScore:10, fundAlias:'Westfield International Growth' },
    { id:'PERF-07', tier:2, domain:'performance', skill:'factor_decomposition', title:'Factor Decomposition Analysis', humanTimeMinutes:50, dataViews:['fund_reported_info','yield_curves'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Valleyview Municipal Bond' },
    { id:'PERF-08', tier:2, domain:'performance', skill:'peer_group_ranking', title:'Peer Group Ranking', humanTimeMinutes:30, dataViews:['fund_reported_info','yield_curves'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Westfield International Growth' },

    // ---- Regulatory (8) ----
    { id:'REG-01', tier:1, domain:'regulatory', skill:'nport_data_quality', title:'N-PORT Data Quality Audit', humanTimeMinutes:15, dataViews:['fund_reported_info','investment_or_security'], goldAnswerTypes:{missing_cusip_count:'scalar',concentrated_positions:'scalar',quality_score:'scalar'}, rubrics:[{id:'r1',description:'Completeness checks',points:3,autoGradeable:true},{id:'r2',description:'Consistency verification',points:3,autoGradeable:false},{id:'r3',description:'Concentration flagging',points:2,autoGradeable:true},{id:'r4',description:'Quality scorecard',points:2,autoGradeable:true}], maxScore:10, fundAlias:'Sentinel Balanced Allocation Fund' },
    { id:'REG-02', tier:2, domain:'regulatory', skill:'liquidity_audit', title:'Liquidity Classification Audit', humanTimeMinutes:45, dataViews:['fund_reported_info','investment_or_security'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Yarrow Credit Opportunities' },
    { id:'REG-03', tier:2, domain:'regulatory', skill:'nport_xml', title:'Form N-PORT XML Preparation', humanTimeMinutes:50, dataViews:['fund_reported_info','investment_or_security'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Zenith Systematic Alpha' },
    { id:'REG-04', tier:2, domain:'regulatory', skill:'13f_report', title:'13F Holdings Report Construction', humanTimeMinutes:40, dataViews:['fund_reported_info','investment_or_security'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'BrookRidge Convertible' },
    { id:'REG-05', tier:2, domain:'regulatory', skill:'xbrl_crosscheck', title:'XBRL Financial Statement Cross-Check', humanTimeMinutes:55, dataViews:['fund_reported_info','investment_or_security'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Cliffside Macro Fund' },
    { id:'REG-06', tier:2, domain:'regulatory', skill:'swing_pricing', title:'Swing Pricing NAV Adjustment', humanTimeMinutes:50, dataViews:['fund_reported_info','investment_or_security'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Driftwood Real Estate' },
    { id:'REG-07', tier:2, domain:'regulatory', skill:'proxy_voting', title:'Proxy Voting Policy Compliance Check', humanTimeMinutes:40, dataViews:['fund_reported_info','investment_or_security'], goldAnswerTypes:{primary_result:'scalar',verification_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary computation correct',points:4,autoGradeable:true},{id:'r2',description:'Methodology and approach',points:3,autoGradeable:false},{id:'r3',description:'Verification and cross-checks',points:3,autoGradeable:true}], maxScore:10, fundAlias:'Edgewood Private Credit' },
    { id:'REG-08', tier:3, domain:'regulatory', skill:'stress_reporting', title:'Regulatory Stress Reporting Package', humanTimeMinutes:240, dataViews:['fund_reported_info','investment_or_security','fund_structure'], goldAnswerTypes:{primary_result:'scalar',completeness_flag:'boolean'}, rubrics:[{id:'r1',description:'Primary analysis correct',points:3,autoGradeable:true},{id:'r2',description:'Methodology and reasoning quality',points:4,autoGradeable:false},{id:'r3',description:'Completeness and deliverable quality',points:3,autoGradeable:false}], maxScore:10, fundAlias:'Yarrow Credit Opportunities' },
  ];

  /* ---------- Render task cards ---------- */
  const tasksGrid = document.getElementById('tasks-grid');
  const tasksCount = document.getElementById('tasks-count');
  let activeFilters = { domain: 'all', tier: 'all' };

  function renderTasks() {
    const filtered = TASKS.filter(t => {
      if (activeFilters.domain !== 'all' && t.domain !== activeFilters.domain) return false;
      if (activeFilters.tier !== 'all' && t.tier !== parseInt(activeFilters.tier)) return false;
      return true;
    });

    tasksGrid.innerHTML = filtered.map(t => {
      const dm = DOMAINS[t.domain];
      return `
        <div class="task-card" data-task-id="${t.id}" tabindex="0" role="button" aria-label="View details for ${t.title}">
          <div class="task-header">
            <span class="task-id" style="color:${dm.color}">${t.id}</span>
            <span class="task-tier t${t.tier}">Tier ${t.tier}</span>
          </div>
          <h4>${t.title}</h4>
          <div class="task-meta">
            <span class="task-domain-badge ${dm.cssClass}">${dm.code}</span>
            <span>${t.humanTimeMinutes} min</span>
            <span>${t.maxScore} pts</span>
          </div>
        </div>`;
    }).join('');

    tasksCount.textContent = `Showing ${filtered.length} of ${TASKS.length} tasks`;

    // Re-attach click handlers
    tasksGrid.querySelectorAll('.task-card').forEach(card => {
      card.addEventListener('click', () => openModal(card.dataset.taskId));
      card.addEventListener('keydown', e => { if (e.key === 'Enter') openModal(card.dataset.taskId); });
    });
  }

  /* ---------- Filters ---------- */
  document.querySelectorAll('.filter-pill').forEach(pill => {
    pill.addEventListener('click', () => {
      const group = pill.dataset.filterGroup;
      const value = pill.dataset.filterValue;

      // Toggle active within group
      document.querySelectorAll(`.filter-pill[data-filter-group="${group}"]`).forEach(p => p.classList.remove('active'));
      pill.classList.add('active');

      activeFilters[group] = value;
      renderTasks();
    });
  });

  /* ---------- Modal ---------- */
  const overlay = document.getElementById('task-modal-overlay');
  const modalBody = document.getElementById('task-modal-body');
  const modalTitle = document.getElementById('task-modal-title');
  let previousFocus = null;

  function openModal(taskId) {
    const task = TASKS.find(t => t.id === taskId);
    if (!task) return;
    const dm = DOMAINS[task.domain];

    previousFocus = document.activeElement;
    modalTitle.textContent = `${task.id} — ${task.title}`;

    const gaHtml = Object.entries(task.goldAnswerTypes)
      .map(([field, type]) => `<li><span class="ga-field">${field}</span> <span class="ga-type">(${type})</span></li>`)
      .join('');

    const rubricRows = task.rubrics
      .map(r => `<tr><td>${r.id}</td><td>${r.description}</td><td style="text-align:center">${r.points}</td><td style="text-align:center">${r.autoGradeable ? 'Yes' : 'No'}</td></tr>`)
      .join('');

    const dvHtml = task.dataViews.map(v => `<li>${v}</li>`).join('');

    modalBody.innerHTML = `
      <div class="modal-section">
        <h4>Metadata</h4>
        <div class="meta-grid">
          <div class="meta-item"><div class="meta-label">Domain</div><div class="meta-value" style="color:${dm.color}">${dm.label}</div></div>
          <div class="meta-item"><div class="meta-label">Tier</div><div class="meta-value">Tier ${task.tier}</div></div>
          <div class="meta-item"><div class="meta-label">Human Time</div><div class="meta-value">${task.humanTimeMinutes} min</div></div>
          <div class="meta-item"><div class="meta-label">Max Score</div><div class="meta-value">${task.maxScore} pts</div></div>
          <div class="meta-item"><div class="meta-label">Skill</div><div class="meta-value mono" style="font-size:.8rem">${task.skill}</div></div>
          <div class="meta-item"><div class="meta-label">Fund Alias</div><div class="meta-value" style="font-size:.8rem">${task.fundAlias}</div></div>
        </div>
      </div>
      <div class="modal-section">
        <h4>Data Views</h4>
        <ul class="data-views-list">${dvHtml}</ul>
      </div>
      <div class="modal-section">
        <h4>Gold Answer Fields</h4>
        <ul class="gold-answer-list">${gaHtml}</ul>
      </div>
      <div class="modal-section">
        <h4>Rubrics</h4>
        <table class="rubric-table">
          <thead><tr><th>ID</th><th>Description</th><th>Points</th><th>Auto</th></tr></thead>
          <tbody>${rubricRows}</tbody>
        </table>
      </div>`;

    overlay.classList.add('open');
    document.body.style.overflow = 'hidden';

    // Focus trap
    const closeBtn = overlay.querySelector('.modal-close');
    closeBtn.focus();
  }

  function closeModal() {
    overlay.classList.remove('open');
    document.body.style.overflow = '';
    if (previousFocus) previousFocus.focus();
  }

  overlay.addEventListener('click', e => {
    if (e.target === overlay) closeModal();
  });
  document.querySelector('.modal-close').addEventListener('click', closeModal);
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && overlay.classList.contains('open')) closeModal();
  });

  /* ---------- Init ---------- */
  renderTasks();

  /* ---------- Expose for leaderboard ---------- */
  window.FundBench = window.FundBench || {};
  window.FundBench.TASKS = TASKS;
  window.FundBench.DOMAINS = DOMAINS;
})();
