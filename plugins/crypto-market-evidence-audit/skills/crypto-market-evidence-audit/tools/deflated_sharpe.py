"""Deflated Sharpe Ratio (DSR) and its building block, the Probabilistic
Sharpe Ratio (PSR).

Reference: Bailey, D. H. and Lopez de Prado, M. (2014), "The Deflated Sharpe
Ratio: Correcting for Selection Bias, Backtest Overfitting, and Non-Normality",
Journal of Portfolio Management, 40(5), 94-107.
Building block: Bailey, D. H. and Lopez de Prado, M. (2012), "The Sharpe
Ratio Efficient Frontier", Journal of Risk, 15(2), 3-44.

These are pure statistics functions with no I/O and no network calls. They
compute exactly what SKILL.md Section 4 ("Validate Statistics, Multiplicity,
And Split Design") asks for, so an audit run does not have to re-derive the
formulas from prose each time.

Hard requirement, matching SKILL.md's own rule: deflating a Sharpe ratio
needs the Sharpe ratios of ALL trials that were considered (the full search
history), not just the winning one. If you only have the winner's number,
you cannot compute a real deflated Sharpe -- report multiplicity as
"unresolved" per SKILL.md Section 4 instead of calling this module with
fabricated inputs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.stats import norm

EULER_MASCHERONI = 0.5772156649015329


@dataclass(frozen=True)
class PSRResult:
    psr: float
    z_stat: float
    benchmark_sr: float
    n_obs: int
    skew: float
    kurtosis: float


@dataclass(frozen=True)
class DSRResult:
    dsr: float
    observed_sr: float
    expected_max_sr_null: float
    n_trials: int
    n_obs: int
    skew: float
    kurtosis: float
    trial_sr_mean: float
    trial_sr_std: float


def probabilistic_sharpe_ratio(
    observed_sr: float,
    benchmark_sr: float,
    n_obs: int,
    skew: float = 0.0,
    kurtosis: float = 3.0,
) -> PSRResult:
    """P(true Sharpe > benchmark_sr | observed_sr, n_obs, return distribution).

    observed_sr and benchmark_sr must be in the SAME per-period units (both
    per-trade, or both daily, etc. -- do not mix an annualized SR with a
    per-period benchmark). skew/kurtosis are of the per-period returns that
    produced observed_sr; kurtosis here is raw kurtosis (normal = 3), not
    excess kurtosis.

    Raises ValueError if n_obs < 2 or the variance term is non-positive
    (degenerate input) rather than silently returning a number.
    """
    if n_obs < 2:
        raise ValueError(
            f"n_obs={n_obs} is too small to estimate a Sharpe ratio's "
            "sampling distribution (need at least 2 return observations)."
        )
    variance_term = 1.0 - skew * observed_sr + ((kurtosis - 1.0) / 4.0) * observed_sr**2
    if variance_term <= 0:
        raise ValueError(
            f"Degenerate PSR input: variance_term={variance_term:.6g} <= 0 "
            f"(observed_sr={observed_sr}, skew={skew}, kurtosis={kurtosis}). "
            "Check that skew/kurtosis were computed on the same return series "
            "as observed_sr."
        )
    z_stat = (observed_sr - benchmark_sr) * math.sqrt(n_obs - 1) / math.sqrt(variance_term)
    return PSRResult(
        psr=float(norm.cdf(z_stat)),
        z_stat=float(z_stat),
        benchmark_sr=benchmark_sr,
        n_obs=n_obs,
        skew=skew,
        kurtosis=kurtosis,
    )


def expected_max_sharpe_under_null(trial_sharpe_ratios) -> float:
    """Estimate E[max of N Sharpe ratios] under the selected-trial null.

    This is the benchmark that a selected (best-of-N) Sharpe ratio must be
    deflated against. It estimates both the trial population mean and its
    cross-trial variation from every Sharpe ratio considered, all computed
    over the same evaluation sample -- not just the winner.

    trial_sharpe_ratios: Sharpe ratio of each of the N trials/variants that
    were tried (parameter grid, feature sets, universes, etc. -- whatever
    SKILL.md's multiple_testing.parameter_combinations / rules_considered
    counted). N = len(trial_sharpe_ratios) must be >= 2.
    """
    sr = np.asarray(trial_sharpe_ratios, dtype=float)
    if sr.ndim != 1:
        raise ValueError(
            f"trial_sharpe_ratios must be a 1D sequence, got shape {sr.shape}."
        )
    if not np.isfinite(sr).all():
        raise ValueError("trial_sharpe_ratios must contain only finite values.")
    n_trials = sr.size
    if n_trials < 2:
        raise ValueError(
            f"Need at least 2 trial Sharpe ratios to estimate cross-trial "
            f"variance, got {n_trials}. With N=1 there is no multiplicity to "
            "correct for -- use probabilistic_sharpe_ratio(sr, 0, n_obs) "
            "directly instead of deflating."
        )
    sr_std = float(sr.std(ddof=1))
    if sr_std == 0.0:
        raise ValueError(
            "All trial Sharpe ratios are identical (std=0) -- expected-max-"
            "under-null is degenerate. Verify the trial list wasn't "
            "accidentally filled with N copies of the same number."
        )
    term1 = (1 - EULER_MASCHERONI) * norm.ppf(1 - 1.0 / n_trials)
    term2 = EULER_MASCHERONI * norm.ppf(1 - 1.0 / (n_trials * math.e))
    # The null distribution is estimated from the complete trial population.
    # Omitting its mean treats a non-zero trial population as zero-centred and
    # understates the selected-max benchmark.
    return float(sr.mean()) + sr_std * (term1 + term2)


def deflated_sharpe_ratio(
    observed_sr: float,
    trial_sharpe_ratios,
    n_obs: int,
    skew: float = 0.0,
    kurtosis: float = 3.0,
) -> DSRResult:
    """DSR = PSR of observed_sr against the expected max Sharpe under the
    null of no skill across len(trial_sharpe_ratios) trials.

    observed_sr should be the Sharpe ratio of the SELECTED (best/reported)
    strategy. trial_sharpe_ratios should include the Sharpe ratios of every
    variant considered (it is fine, and typical, for observed_sr to also be
    the max of trial_sharpe_ratios). n_obs, skew, kurtosis describe the
    return series that produced observed_sr specifically.

    A DSR well below the confidence threshold you care about (commonly 0.95)
    means: after accounting for how many things were tried, the observed
    Sharpe is not distinguishable from what pure search over noise would be
    expected to produce. That is a finding for SKILL.md's multiplicity gate,
    not proof the strategy is bad -- report it as such.
    """
    sr0 = expected_max_sharpe_under_null(trial_sharpe_ratios)
    psr_result = probabilistic_sharpe_ratio(observed_sr, sr0, n_obs, skew, kurtosis)
    return DSRResult(
        dsr=psr_result.psr,
        observed_sr=observed_sr,
        expected_max_sr_null=sr0,
        n_trials=len(trial_sharpe_ratios),
        n_obs=n_obs,
        skew=skew,
        kurtosis=kurtosis,
        trial_sr_mean=float(np.asarray(trial_sharpe_ratios, dtype=float).mean()),
        trial_sr_std=float(np.asarray(trial_sharpe_ratios, dtype=float).std(ddof=1)),
    )


def _self_test() -> None:
    """Demonstrates the deflation effect on synthetic data. Not a full test
    suite -- a sanity check that the formulas behave the way the literature
    says they should, runnable with no test framework."""
    rng = np.random.default_rng(7)

    # --- Case 1: pure noise, many trials. The best-of-N Sharpe on pure noise
    # looks "significant" against a naive benchmark of 0, but should NOT
    # clear a reasonable DSR bar once deflated against the same N trials.
    n_obs = 250  # e.g., ~1 trading year of daily returns
    n_trials = 100
    trial_returns = rng.normal(loc=0.0, scale=1.0, size=(n_trials, n_obs))
    trial_srs = trial_returns.mean(axis=1) / trial_returns.std(axis=1, ddof=1)
    best_idx = int(np.argmax(trial_srs))
    best_sr = float(trial_srs[best_idx])
    best_returns = trial_returns[best_idx]
    skew = float(_skewness(best_returns))
    kurt = float(_kurtosis(best_returns))

    naive_psr = probabilistic_sharpe_ratio(best_sr, 0.0, n_obs, skew, kurt)
    dsr = deflated_sharpe_ratio(best_sr, trial_srs, n_obs, skew, kurt)

    print(f"[noise, N={n_trials}] best raw SR={best_sr:.3f}")
    print(f"  naive PSR vs 0            = {naive_psr.psr:.3f} (looks good on pure noise -- that's the bug DSR fixes)")
    print(f"  expected max SR under null= {dsr.expected_max_sr_null:.3f}")
    print(f"  DSR (deflated)            = {dsr.dsr:.3f} (should be much lower than naive PSR)")
    assert dsr.dsr < naive_psr.psr, "DSR should deflate the naive PSR on pure noise"

    # --- Case 2: real, small edge, few trials. Deflation should cost much
    # less when N is small and the edge is real.
    n_trials_small = 3
    true_edge = 0.05
    trial_returns_small = rng.normal(loc=0.0, scale=1.0, size=(n_trials_small - 1, n_obs))
    real_returns = rng.normal(loc=true_edge, scale=1.0, size=n_obs)
    all_returns = np.vstack([trial_returns_small, real_returns[None, :]])
    all_srs = all_returns.mean(axis=1) / all_returns.std(axis=1, ddof=1)
    winner_sr = float(all_srs[-1])
    dsr_small = deflated_sharpe_ratio(
        winner_sr, all_srs, n_obs,
        float(_skewness(real_returns)), float(_kurtosis(real_returns)),
    )
    print(f"\n[small search, N={n_trials_small}, real edge] winner SR={winner_sr:.3f}")
    print(f"  DSR = {dsr_small.dsr:.3f} (should survive deflation much better than the N=100 noise case)")
    assert dsr_small.dsr > dsr.dsr, "a real edge under a small search should deflate less than pure noise under a large search"

    # --- Guard rails ---
    try:
        deflated_sharpe_ratio(1.0, [1.0], 100)
        raise AssertionError("should have rejected N=1 trial list")
    except ValueError:
        print("\n[guard] N=1 trial list correctly rejected")

    try:
        probabilistic_sharpe_ratio(1.0, 0.0, 1)
        raise AssertionError("should have rejected n_obs=1")
    except ValueError:
        print("[guard] n_obs=1 correctly rejected")

    print("\nAll deflated_sharpe self-tests passed.")


def _skewness(x: np.ndarray) -> float:
    x = np.asarray(x, dtype=float)
    m = x.mean()
    s = x.std(ddof=0)
    return float(np.mean((x - m) ** 3) / s**3) if s > 0 else 0.0


def _kurtosis(x: np.ndarray) -> float:
    x = np.asarray(x, dtype=float)
    m = x.mean()
    s = x.std(ddof=0)
    return float(np.mean((x - m) ** 4) / s**4) if s > 0 else 3.0


if __name__ == "__main__":
    _self_test()
