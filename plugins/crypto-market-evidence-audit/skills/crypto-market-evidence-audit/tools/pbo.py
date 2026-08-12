"""Probability of Backtest Overfitting (PBO) via Combinatorially Symmetric
Cross-Validation (CSCV).

Reference: Bailey, D. H., Borwein, J., Lopez de Prado, M., and Zhu, Q. J.
(2015), "The Probability of Backtest Overfitting", Journal of Computational
Finance, 20(4).

Computes exactly what SKILL.md Section 4 asks for under "Consider
combinatorial purged cross-validation only when its split count and
interpretation are reproducible" -- this module is that reproducible
implementation, so the split count and method don't have to be re-derived
from prose in every audit.

Hard requirement, matching SKILL.md's own rule: PBO needs the performance
history of EVERY trial/variant considered, aligned on the same time index --
not just the winning strategy's returns. If you only have the winner's
equity curve, you cannot compute PBO; report multiplicity as "unresolved"
per SKILL.md Section 4 instead of calling this module with fabricated
inputs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import combinations

import numpy as np
from scipy.stats import rankdata


@dataclass(frozen=True)
class PBOResult:
    pbo: float
    n_combinations: int
    n_blocks: int
    n_trials: int
    logits: np.ndarray  # lambda_c for every combination, for inspection/plotting


def _default_metric(returns_by_trial: np.ndarray) -> np.ndarray:
    """Sharpe-like metric per column (trial): mean / std, ddof=1.
    returns_by_trial shape: (n_periods, n_trials)."""
    mean = returns_by_trial.mean(axis=0)
    std = returns_by_trial.std(axis=0, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        sr = np.where(std > 0, mean / std, -np.inf)
    return sr


def probability_of_backtest_overfitting(
    performance_matrix,
    n_blocks: int = 16,
    metric_fn=None,
) -> PBOResult:
    """CSCV estimate of PBO.

    performance_matrix: array-like, shape (T periods, N trials/variants).
    Each column is one strategy variant's per-period return series over the
    SAME T periods (same time index for every column -- align before
    calling). This is the "full search history" SKILL.md's multiplicity
    section requires; a single strategy's return series cannot produce a
    PBO estimate.

    n_blocks: number of contiguous time blocks to split T into (S in the
    original paper). Must be even and >= 4. T must be divisible by n_blocks.
    16 is the value used in the reference paper; smaller values run faster
    but resolve overfitting less precisely, larger values cost
    C(n_blocks, n_blocks/2) combinations (grows fast: 16->12870, 20->184756).

    metric_fn: callable(returns_by_trial) -> 1D array of per-trial metric
    values, given returns_by_trial of shape (n_periods_in_split, n_trials).
    Defaults to a Sharpe-like mean/std. Pass your own for e.g. cost-after
    PnL, profit factor, or anything else SKILL.md's Section 4 tracks --
    the CSCV mechanics don't depend on which metric is used, as long as
    "higher is better".

    Returns PBOResult.pbo in [0, 1]. Values near 0.5 are the textbook
    signature of a search over strategies with no real edge (the in-sample
    winner is no better than a coin flip out-of-sample); values well below
    0.5 support that the in-sample selection process is finding something
    real; PBO above 0.5 means the process is anti-predictive.
    """
    M = np.asarray(performance_matrix, dtype=float)
    if M.ndim != 2:
        raise ValueError(f"performance_matrix must be 2D (periods x trials), got shape {M.shape}")
    n_periods, n_trials = M.shape
    if not np.isfinite(M).all():
        raise ValueError("performance_matrix must contain only finite values.")
    if n_trials < 2:
        raise ValueError(f"Need at least 2 trial columns to select an in-sample winner, got {n_trials}.")
    if n_blocks < 4 or n_blocks % 2 != 0:
        raise ValueError(f"n_blocks must be even and >= 4, got {n_blocks}.")
    if n_periods % n_blocks != 0:
        raise ValueError(
            f"n_periods={n_periods} is not divisible by n_blocks={n_blocks}. "
            "Trim or pad the performance matrix so blocks are equal-sized -- "
            "unequal blocks bias the combinatorial symmetry the method relies on."
        )

    metric_fn = metric_fn or _default_metric
    blocks = np.array_split(np.arange(n_periods), n_blocks)
    half = n_blocks // 2
    block_indices = range(n_blocks)

    logits = []
    for combo in combinations(block_indices, half):
        is_blocks = combo
        oos_blocks = [b for b in block_indices if b not in combo]
        is_idx = np.concatenate([blocks[b] for b in is_blocks])
        oos_idx = np.concatenate([blocks[b] for b in oos_blocks])

        is_metric = metric_fn(M[is_idx, :])
        oos_metric = metric_fn(M[oos_idx, :])
        is_metric = np.asarray(is_metric, dtype=float)
        oos_metric = np.asarray(oos_metric, dtype=float)
        if is_metric.shape != (n_trials,) or oos_metric.shape != (n_trials,):
            raise ValueError(
                "metric_fn must return one finite metric for each trial "
                f"(expected shape ({n_trials},), got {is_metric.shape} and {oos_metric.shape})."
            )
        if not np.isfinite(is_metric).all() or not np.isfinite(oos_metric).all():
            raise ValueError(
                "metric_fn returned a non-finite value. Remove or explicitly handle "
                "degenerate trials before estimating PBO."
            )

        winner = int(np.argmax(is_metric))
        # relative rank of the IS-winner's OOS performance among all trials
        ranks = rankdata(oos_metric, method="average")  # 1..n_trials, ties averaged
        omega = ranks[winner] / (n_trials + 1)
        omega = min(max(omega, 1e-9), 1 - 1e-9)  # guard the logit at the boundary
        lam = math.log(omega / (1 - omega))
        logits.append(lam)

    logits_arr = np.asarray(logits, dtype=float)
    pbo = float(np.mean(logits_arr <= 0))
    return PBOResult(
        pbo=pbo,
        n_combinations=len(logits_arr),
        n_blocks=n_blocks,
        n_trials=n_trials,
        logits=logits_arr,
    )


def _self_test() -> None:
    """Sanity checks against the two textbook regimes: pure noise (PBO near
    0.5) and a genuinely dominant strategy (PBO near 0)."""
    rng = np.random.default_rng(11)

    # --- Case 1: pure noise, no real edge anywhere. Classic result: PBO
    # clusters around 0.5 because the IS winner is just noise.
    n_periods, n_trials = 480, 50  # 480 divisible by 16
    noise = rng.normal(loc=0.0, scale=1.0, size=(n_periods, n_trials))
    result_noise = probability_of_backtest_overfitting(noise, n_blocks=16)
    print(f"[pure noise] PBO={result_noise.pbo:.3f} over {result_noise.n_combinations} combinations "
          f"(noise benchmarks vary materially around 0.5)")
    assert 0.2 < result_noise.pbo < 0.8, (
        f"pure noise PBO={result_noise.pbo:.3f} is far from the broad null range -- check the implementation"
    )

    # --- Case 2: one trial has a real, consistent edge; the rest are noise.
    # The real strategy should usually win both IS and OOS, so PBO should be
    # low (well below 0.5).
    perf = rng.normal(loc=0.0, scale=1.0, size=(n_periods, n_trials))
    perf[:, 0] += 0.15  # trial 0 has a real, consistent positive drift
    result_edge = probability_of_backtest_overfitting(perf, n_blocks=16)
    print(f"[one real edge among {n_trials}] PBO={result_edge.pbo:.3f} "
          f"(expect well below the pure-noise case)")
    assert result_edge.pbo < result_noise.pbo, (
        "a genuinely dominant strategy should show lower PBO than pure noise"
    )

    # --- Guard rails ---
    try:
        probability_of_backtest_overfitting(noise, n_blocks=15)  # odd
        raise AssertionError("should have rejected odd n_blocks")
    except ValueError:
        print("[guard] odd n_blocks correctly rejected")

    try:
        probability_of_backtest_overfitting(noise[:-1, :], n_blocks=16)  # not divisible
        raise AssertionError("should have rejected non-divisible period count")
    except ValueError:
        print("[guard] non-divisible n_periods correctly rejected")

    try:
        probability_of_backtest_overfitting(noise[:, :1], n_blocks=16)  # single trial
        raise AssertionError("should have rejected a single trial column")
    except ValueError:
        print("[guard] single-trial matrix correctly rejected")

    malformed_metric = lambda _: np.array([0.0])
    try:
        probability_of_backtest_overfitting(noise, n_blocks=16, metric_fn=malformed_metric)
        raise AssertionError("should have rejected a metric with the wrong output shape")
    except ValueError:
        print("[guard] malformed metric output correctly rejected")

    print("\nAll pbo self-tests passed.")


if __name__ == "__main__":
    _self_test()
