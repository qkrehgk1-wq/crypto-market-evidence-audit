# crypto-market-evidence-audit

A Claude Code skill that treats a crypto trading strategy as a falsifiable
hypothesis, not a promise of profit. It audits whether a strategy's data,
timing, execution assumptions, and forward evidence actually justify moving
to the next research stage -- and it will not tell you to go live.

## Why this exists

Retail crypto backtests fail in a small number of very common, very
expensive ways: signals generated from a candle close that then assume a
fill at that same close (lookahead bias), fees and perpetual funding left
out of the PnL, a parameter grid searched until something looked good with
no correction for how many things were tried, and no holdout period at all.
Each mistake alone can turn a genuinely mediocre strategy into one that
looks like a Sharpe-2 winner on paper.

This skill runs a structured audit against exactly those failure modes and
stops at whichever of four verdicts the evidence actually supports:
`REJECT`, `COLLECT` (more read-only data needed), `PAPER` (ready for a
paper-trading observer only), or `REVIEW` (evidence is fine, a human still
has to sign off on risk/legal/account facts). There is no fifth verdict
that approves live capital -- that decision is deliberately kept outside
what a skill is allowed to conclude.

## What it caught in testing

Run against a synthetic strategy submission with five deliberately planted,
realistic mistakes (RSI signal from a candle close assumed to fill at that
same close, no fees/funding modeled on a perpetual, 42 parameter
combinations searched with only the winner reported, no holdout period, and
a request to skip paper trading straight to live) -- the skill correctly
flagged all five and returned `REJECT`, with the lookahead-bias and
multiple-testing findings identified as the two structurally worst.

## What's included

- `SKILL.md` -- the audit method, required inputs, and the fixed output
  contract (claim, evidence inventory, integrity findings, execution
  realism, statistical evidence, regime stress, risk/venue operations,
  evidence scorecard, verdict).
- `references/evidence-schema.md` -- a compact JSON manifest for the
  strategy contract, data, execution model, validation protocol, and
  forward ledger, so evidence can be handed to the skill in one shot.
- `tools/deflated_sharpe.py` -- Deflated Sharpe Ratio and its Probabilistic
  Sharpe Ratio building block (Bailey & Lopez de Prado, 2012 / 2014).
- `tools/pbo.py` -- Probability of Backtest Overfitting via Combinatorially
  Symmetric Cross-Validation (Bailey, Borwein, Lopez de Prado, Zhu, 2015).

Both `tools/` modules are runnable directly (`python tools/pbo.py`) and
their self-tests demonstrate the effect they exist to catch: a best-of-100
Sharpe ratio on pure noise looks ~99% significant against a naive zero
benchmark, and drops to essentially coin-flip odds once correctly deflated
against the other 99 trials it was picked from. Both explicitly require the
*full search history* (every trial's Sharpe ratio, or every trial's aligned
return series) -- they refuse degenerate input rather than silently
returning a number, matching the skill's own rule that multiplicity gets
marked `unresolved` rather than papered over when that history is missing.

## Install

```
/plugin marketplace add qkrehgk1-wq/crypto-market-evidence-audit
/plugin install crypto-market-evidence-audit@crypto-market-evidence-audit
```

## Scope

Covers spot, perpetual/dated futures, isolated margin, and binary
prediction markets, using public or read-only data only. It never asks for
withdrawal, borrowing, or trading credentials, and it never generates a buy
or sell signal.

## License

MIT
