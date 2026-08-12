# tools/

Reference implementations for the two hardest calculations SKILL.md's
Section 4 (multiplicity gate) asks for. Prose instructions alone let each
audit re-derive these formulas slightly differently; these give one
reproducible implementation instead.

## Files

- `deflated_sharpe.py` -- Deflated Sharpe Ratio (DSR) and its building
  block, the Probabilistic Sharpe Ratio (PSR). Bailey & Lopez de Prado
  (2012, 2014).
- `pbo.py` -- Probability of Backtest Overfitting (PBO) via Combinatorially
  Symmetric Cross-Validation (CSCV). Bailey, Borwein, Lopez de Prado, Zhu
  (2015).

Run either file directly (`python tools/deflated_sharpe.py` /
`python tools/pbo.py`) to execute its self-test: synthetic pure-noise data
shows the expected deflation/overfitting signature, synthetic real-edge data
shows it survives much better, and malformed inputs are rejected rather than
silently miscomputed.

## Data requirements (read before calling these)

Runtime: Python with `numpy` and `scipy` installed. The functions are
deliberately local-only: they neither fetch market data nor place orders.

Both functions need the **full search history**, not just the winning
strategy:

- `deflated_sharpe_ratio` needs the Sharpe ratio of every trial/variant
  considered (parameter grid, feature sets, universes -- whatever
  `evidence-schema.md`'s `multiple_testing.parameter_combinations` /
  `rules_considered` counted), all computed over the same evaluation sample.
- `probability_of_backtest_overfitting` needs a full (periods x trials)
  matrix of every trial's per-period returns aligned on the same time index.

If only the winning strategy's numbers are available, **do not call these
with fabricated placeholder data to produce a number**. Per SKILL.md
Section 4: mark multiplicity as **unresolved** and say so in the audit
output. A missing search history is itself a finding, not a gap to paper
over.

## Units and edge cases

- `observed_sr` / `trial_sharpe_ratios` must be in the same per-period units
  (don't mix an annualized Sharpe with per-trade trial Sharpes).
- `kurtosis` in `deflated_sharpe.py` is raw kurtosis (normal = 3), not
  excess kurtosis.
- `probability_of_backtest_overfitting`'s `n_blocks` must be even and the
  period count must divide evenly by it; 16 (the paper's value) costs 12,870
  combinations, 20 costs 184,756 -- raise `n_blocks` only if you actually
  need the extra resolution.
