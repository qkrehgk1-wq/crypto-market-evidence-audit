# Evidence Manifest Schema

Use this schema as a compact input contract. Mark unavailable fields as `null`
and explain why; do not invent values.

```json
{
  "hypothesis_id": "venue-rule-v1",
  "as_of_utc": "2026-08-12T00:00:00Z",
  "strategy_contract": {
    "venue": "Binance",
    "market_type": "spot|perpetual|margin|prediction",
    "universe_rule": "pre-registered selection rule",
    "decision_time": "timestamp and availability rule",
    "entry_exit": "deterministic rule"
  },
  "data": {
    "sources": ["official endpoint or immutable file"],
    "range_utc": ["start", "end"],
    "cadence": "1m",
    "rows": 0,
    "missing_intervals": [],
    "repairs": []
  },
  "point_in_time": {
    "event_timestamp": "source event timestamp definition",
    "availability_timestamp": "when strategy could first use the value",
    "receipt_timestamp": "optional local receipt timestamp",
    "revisions_possible": false,
    "revision_policy": "immutable|versioned|unknown"
  },
  "execution": {
    "order_type": "limit|market|simulated",
    "decision_to_fill_latency_ms": null,
    "fees": "source and value",
    "slippage_model": "source and value",
    "funding_or_borrow": "source and value",
    "minimum_notional": null,
    "liquidation_model": "not applicable or method"
  },
  "validation": {
    "train": ["start", "end"],
    "walk_forward": [],
    "holdout": ["start", "end"],
    "variants_tested": [],
    "holdout_touched_before_freeze": false,
    "mode": "chronological|purged-embargo|cpcv",
    "max_label_or_holding_horizon": "e.g. 5m",
    "purge_window": null,
    "embargo_window": null
  },
  "multiple_testing": {
    "rules_considered": 1,
    "parameter_combinations": 1,
    "universes_considered": 1,
    "retries_or_stopping_rules": [],
    "search_history_complete": false,
    "deflated_sharpe": null,
    "pbo": null,
    "method_and_assumptions": null
  },
  "regime_stress": {
    "definitions_frozen_before_results": false,
    "trend": "definition or null",
    "volatility": "definition or null",
    "liquidity": "definition or null",
    "funding": "definition or not applicable",
    "stress_windows": []
  },
  "risk": {
    "leverage_or_gross_exposure": null,
    "liquidation_model": "not applicable or method",
    "resampling_method": "none|iid|block-bootstrap",
    "simulations": 0,
    "block_length_rationale": null,
    "drawdown_quantiles": {}
  },
  "venue_operations": {
    "official_sources": [],
    "verified_at_utc": null,
    "rate_limit_model": null,
    "filter_version": null,
    "partial_fill_and_rejection_model": null,
    "maintenance_or_outage_policy": null,
    "history_retention_limit": null
  },
  "audit_provenance": {
    "strategy_author": "person|agent|unknown",
    "auditor": "person|agent|unknown",
    "independent_review_required": true
  },
  "forward_ledger": {
    "mode": "paper|live-readonly-reconciliation",
    "integrity": "append-only|hash-chain|unknown",
    "independent_closed_trades": 0,
    "reconciled": false
  }
}
```

Minimum performance rows must include: `trade_id`, `hypothesis_id`,
`symbol`, `decision_at_utc`, `entry_at_utc`, `exit_at_utc`, `entry_quote`,
`exit_quote`, `fees`, `funding_or_interest`, `net_pnl`, and `close_reason`.
Add `regime_labels_at_decision`, `order_status`, `fill_quantity`,
`rejection_reason`, and `venue_rule_version` when applicable.

For a binary prediction position also include: `market_id`, `side`,
`expiry_at_utc`, `settlement_source`, `settlement_price_or_outcome`, and
whether the reported price was an executable quote or a midpoint.
