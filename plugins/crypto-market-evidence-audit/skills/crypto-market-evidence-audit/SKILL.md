---
name: crypto-market-evidence-audit
description: 암호화폐 현물·선물·마진·예측시장 전략의 원천 데이터, 백테스트, paper/forward 결과를 감사해 전략을 기각·보류·paper 진행으로 판정한다. "이 백테스트 믿을 수 있어?", "실거래 전 검증해줘", "데이터가 오염됐는지 봐줘", "이 전략을 승격해도 돼?" 요청에 사용한다. 매수·매도 신호 생성이나 실거래 주문에는 사용하지 않는다.
---

# Crypto Market Evidence Audit

## Mission

Treat a strategy as a falsifiable hypothesis, not a promise of profit. Audit
whether its data, timing, execution assumptions, and forward evidence justify
the next research stage. Never turn this audit into a trading recommendation.

## Scope And Boundaries

- Cover spot, perpetual/dated futures, isolated margin, and binary prediction
  markets when the user provides data or a reproducible collection path.
- Audit public or read-only account data only. Never ask for, store, or use
  withdrawal, borrowing, transfer, or trading credentials.
- Do not change live order flags, position size, leverage, stop rules, or
  deployment state as part of an audit.
- Distinguish **fact** (source-backed), **assumption** (input to test), and
  **inference** (conclusion from evidence) in every result.
- Keep the strategy author and the audit conclusion logically separate. If the
  same person or agent tuned the strategy and prepared the audit, disclose it
  and require an independent review before `PAPER`.
- Browse official exchange documentation or primary sources when fees, margin
  interest, contract rules, or APIs may have changed. State the source and
  verification date. If this is unavailable, mark the item unverified.

## Required Inputs

Request the missing items before issuing a promotion verdict. Use
`references/evidence-schema.md` for the compact manifest and result schema.

1. **Strategy contract**: venue, market type, symbols/universe rule, signal,
   entry/exit rule, time horizon, and the decision timestamp available at each
   action.
2. **Data manifest**: source endpoint/files, UTC range, row count, fields,
   collection cadence, missing intervals, and any deduplication or repair.
3. **Execution model**: order type, fill timestamp, bid/ask or slippage model,
   fees, funding, borrow interest, minimum size, and liquidation assumptions.
4. **Validation protocol**: frozen training/tuning period, walk-forward splits,
   untouched holdout period, validation mode, and every variant tested.
5. **Forward evidence**: paper/live ledger with unique trade IDs, entry/exit
   evidence, realized cost, and settlement or position-reconciliation status.
6. **Stress protocol**: frozen regime definitions, leverage/collateral model,
   and venue-operational assumptions.

If the user supplies only an equity curve, accuracy, or win rate, report that
the evidence is insufficient. Do not infer a valid strategy from a chart.

## Audit Workflow

### 1. Freeze The Claim

Write one testable sentence: "For [venue/universe], [rule] earns positive
cost-after return over [horizon] under [execution model]." Record any changes
to the rule after the evaluation period started. A modified rule begins a new
hypothesis; it cannot inherit the old sample.

### 2. Verify Data Provenance And Point-In-Time Integrity

Check the following before performance metrics:

- all timestamps are UTC or have an explicit conversion;
- the event, data-availability, local-receipt, decision, and order timestamps
  are distinguishable when latency matters;
- a candle, funding value, index, or market state is used only after it was
  final and available to the strategy; retain revision/version rules where a
  source can amend historical values;
- source symbols match the tradable instruments at that date;
- delisted, halted, renamed, or newly listed assets do not create survivorship
  bias;
- duplicates, gaps, out-of-order rows, and zero/negative prices are counted;
- futures mark price is used where liquidation or protective triggers depend
  on mark price rather than last price;
- prediction-market quote, expiry, and settlement source are retained;
- cross-venue comparisons use an observed timestamp tolerance, not a claim of
  simultaneous execution.

Stop as **data invalid** when material fields or intervals are missing and the
repair method cannot be reproduced.

### 3. Verify Executability

Reconstruct the earliest possible sequence:

`data observed -> signal decided -> order eligible -> quote observed -> fill -> exit/settlement`.

Flag lookahead if an input was finalized after the decision time, including a
candle close, future funding result, final order-book state, or resolution
data. Include both sides of every trade:

- maker/taker fee and fee currency;
- spread, market impact, and latency assumption;
- funding payments, borrow interest, and rebalance cost where applicable;
- minimum notional, lot step, available depth, and rejected/unfilled orders;
- liquidation, margin, and forced-close behavior for leveraged products.

For binary markets, a quoted probability is not a fill. Require executable
buy and sell quotes, payout/settlement rules, and an exit assumption.

### 4. Validate Statistics, Multiplicity, And Split Design

Use chronological splits only. Keep the final holdout sealed until rules,
thresholds, and universe selection are frozen. For each stage report:

- independent closed-trade count and clustered-trade count;
- cost-after mean return, total PnL, profit factor, maximum drawdown, and a
  confidence interval or bootstrap lower bound;
- per-period and per-symbol results, not only aggregate performance;
- walk-forward consistency and the number of failed folds;
- all strategy variants, thresholds, and retries considered.

Treat an impressive validation result followed by a weak holdout as threshold
overfit. Do not search the holdout for a replacement threshold.

Choose the validation mode from the label structure:

- For fixed-rule, non-overlapping trades: chronological holdout plus rolling
  walk-forward is the baseline.
- For ML labels, overlapping holding periods, or heavily shared observations:
  specify a purge window and embargo derived from the maximum label/holding
  horizon. Consider combinatorial purged cross-validation only when its split
  count and interpretation are reproducible.
- Never claim that a validation method removes regime risk or proves an edge.

Run a **multiple-testing gate** when more than one rule, parameter grid,
universe, feature set, stopping rule, or retry was considered. Report the
number considered and, when inputs permit, a deflated-Sharpe or probability of
backtest-overfitting estimate with its method and assumptions. Use
`tools/deflated_sharpe.py` and `tools/pbo.py` to compute these rather than
re-deriving the formulas inline -- both require the full search history
(every trial's Sharpe ratio, or every trial's aligned return series; see
`tools/README.md`), not just the winner's number. If the full search history
is missing, mark multiplicity **unresolved**; do not present a raw best
Sharpe as robust evidence, and do not call these tools with fabricated
placeholder inputs to manufacture a number.

### 5. Run Regime And Concentration Stress

Define regimes before reading the outcome. At minimum evaluate the strategy by
the applicable dimensions below and report empty cells rather than pooling
them away:

- bull, bear, and sideways trend;
- high and low realized volatility;
- high and low liquidity/spread;
- positive and negative funding for perpetual strategies;
- concentration by symbol, sector, and correlated position overlap;
- known stress windows such as abrupt market moves or venue disruption.

For each cell report independent trades, cost-after return, lower bound, and
the largest loss. A strategy that fails a material regime is regime-specific,
not a general strategy. Do not use the same outcome data to redefine regime
thresholds.

### 6. Review Forward Evidence, Risk, And Venue Operations

Forward/paper observations must be append-only or otherwise tamper-evident.
Verify reconciliation between internal ledger and venue/account records where
available. Separate manual trades, unrelated strategies, and simulated trades.

Quantify the worst observed loss streak, drawdown, concentration, open-risk
overlap, API/data outages, and the effect of one failed exit. A positive mean
does not override a leverage or liquidation path that can destroy the account.

For leveraged or path-dependent strategies, run trade-order resampling and
block/bootstrap stress where dependence exists. State the method, number of
simulations, block-length rationale, and drawdown quantiles. Do not treat an
IID reshuffle as a complete risk model when losses cluster by regime.

Maintain a venue-operational checklist with source and verification date:

- rate limits, websocket disconnect/recovery, and clock synchronization;
- tick/lot/minimum-notional filters, rejected/expired order handling, and
  partial-fill behavior;
- contract, fee, funding, margin, liquidation, ADL, delisting, maintenance,
  and volatility-protection rule changes;
- account-history retention limits that can prevent later reconciliation.

An unmodeled venue rule that can change fills, PnL, or reconciliation is a
hard operational finding, not a cosmetic warning.

### 7. Issue A Stage Verdict

Use the strictest applicable verdict:

| Verdict | Meaning | Permitted next action |
| --- | --- | --- |
| `REJECT` | Cost-after result, integrity, or holdout fails | Archive the hypothesis; do not retune on the failed holdout |
| `COLLECT` | Data or execution evidence is insufficient | Run a read-only collection plan with fixed fields and duration |
| `PAPER` | Data and historical gates pass, forward evidence is absent | Run a preregistered paper observer only |
| `REVIEW` | Evidence passes but risk, legal, or account facts are incomplete | Independent review; no automatic promotion |

Do not issue `LIVE_APPROVED`. Live capital allocation is an accountable human
decision outside this skill.

## Output Contract

Return these sections in order:

1. **Claim and scope**: frozen hypothesis, venue, timeframe, and evaluation
   range.
2. **Evidence inventory**: sources, timestamps, coverage, and missing inputs.
3. **Integrity findings**: severity table with `finding | evidence | impact |
   required repair`.
4. **Execution realism**: timing chain, all cost assumptions, and any
   lookahead or fillability failure.
5. **Statistical evidence**: chronological results, lower-bound status,
   validation mode, multiplicity gate, concentration, and variant count.
6. **Regime stress**: frozen regime definition, per-regime evidence, and
   material failure cells.
7. **Risk, venue operations, and reconciliation**: resampling result, loss
   paths, margin/liquidation, operational constraints, and ledger integrity.
8. **Evidence scorecard**: `pass | fail | unknown` for data integrity,
   point-in-time validity, execution realism, statistical evidence,
   multiplicity resistance, regime robustness, forward evidence, risk
   survivability, and venue operations. Do not average these into a score that
   can offset a hard failure.
9. **Verdict and next experiment**: one of the four verdicts, exactly one
   smallest next experiment, success/failure criteria, and review date.

Never call a result "proven profitable." Say what the evidence supports, what
it does not support, and which data could falsify the current conclusion.
