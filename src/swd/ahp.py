"""AHP weights of criteria K1-K4 and the weighted ranking of alternatives A0-A3."""

import math
from collections.abc import Sequence
from itertools import combinations

import numpy as np
import pandas as pd

from swd.model import CRITERIA

CR_THRESHOLD = 0.10
"""Pairwise comparisons with a consistency ratio at or above this value must be revised."""

RANDOM_INDEX: dict[int, float] = {1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32}
"""Saaty's random consistency index: mean consistency index of random reciprocal matrices of
size n, the denominator of the consistency ratio."""

CONSTANT_RTOL = 1e-9
"""Relative difference below which ``Ranker`` treats the values of a criterion as equal."""

SAATY_SCALE: tuple[float, ...] = (
    *(float(k) for k in range(9, 1, -1)),
    1.0,
    *(1 / k for k in range(2, 10)),
)
"""Values of one comparison (Ki, Kj) on the Saaty scale, from "Ki 9 times as important" through
"equally important" to "Kj 9 times as important"."""

SAATY_MIN = SAATY_SCALE[-1]
SAATY_MAX = SAATY_SCALE[0]

PAIRS: tuple[tuple[str, str], ...] = tuple(combinations(CRITERIA, 2))
"""Criteria pairs compared by the investor, in the order of ``Ahp.from_comparisons``:
(K1, K2), (K1, K3), (K1, K4), (K2, K3), (K2, K4), (K3, K4)."""

PROFILE_COMPARISONS: dict[str, tuple[float, ...]] = {
    "cautious": (1 / 3, 1 / 2, 2, 2, 4, 3),
    "balanced": (1, 2, 3, 2, 3, 2),
    "growth": (4, 5, 5, 2, 2, 1),
}
"""Pairwise comparisons of the ready-made investor profiles, in the order of ``PAIRS``.

- cautious: drawdown (K2) first, then drift (K3), final value (K1) and work (K4),
- balanced: final value (K1) and drawdown (K2) equally important, then K3 and K4,
- growth: final value (K1) clearly first, the rest close to each other.
"""


def nearest_saaty(value: float) -> float:
    """Value of ``SAATY_SCALE`` closest to a positive ``value`` on a logarithmic scale."""
    if value <= 0:
        raise ValueError("value must be positive")
    return min(SAATY_SCALE, key=lambda s: abs(math.log(s / value)))


def saaty_towards(current: float, target: float) -> float:
    """``target`` rounded to ``SAATY_SCALE``, at least one step away from ``current``.

    When rounding gives back the current value, the result is the neighbouring scale value in
    the direction of ``target``, so a revised comparison always differs from the current one
    (unless ``target`` equals ``current`` or the scale ends).
    """
    current = nearest_saaty(current)
    suggestion = nearest_saaty(target)
    if suggestion != current or math.isclose(target, current):
        return suggestion
    position = SAATY_SCALE.index(current)
    # The scale is descending, so a larger value is one position to the left.
    position += -1 if target > current else 1
    return SAATY_SCALE[min(max(position, 0), len(SAATY_SCALE) - 1)]


def comparison_matrix(comparisons: Sequence[float]) -> np.ndarray:
    """Build the reciprocal comparison matrix of K1-K4 from comparisons in ``PAIRS`` order.

    A value ``a`` for the pair (Ki, Kj) means Ki is ``a`` times as important as Kj. The matrix
    gets ``a`` at ``[i, j]``, ``1 / a`` at ``[j, i]`` and ones on the diagonal.
    """
    values = np.asarray(comparisons, dtype=float)
    if values.shape != (len(PAIRS),):
        raise ValueError(f"expected {len(PAIRS)} comparisons, one per pair of criteria")
    index = {code: i for i, code in enumerate(CRITERIA)}
    matrix = np.ones((len(CRITERIA), len(CRITERIA)))
    for (first, second), value in zip(PAIRS, values, strict=True):
        if value <= 0:
            raise ValueError("comparisons must be positive")
        matrix[index[first], index[second]] = value
        matrix[index[second], index[first]] = 1 / value
    return matrix


def _read_only(array: np.ndarray) -> np.ndarray:
    array.setflags(write=False)
    return array


PROFILES: dict[str, np.ndarray] = {
    name: _read_only(comparison_matrix(values)) for name, values in PROFILE_COMPARISONS.items()
}
"""Ready-made investor profiles: read-only pairwise comparison matrices of K1-K4 on the Saaty
scale."""


class Ahp:
    """Criteria weights from a pairwise comparison matrix (eigenvector method).

    Attributes:
        matrix: read-only copy of the 4 x 4 reciprocal matrix on the Saaty scale (1/9-9), rows
            and columns in the order K1-K4, ``matrix[i, j]`` says how much more important
            criterion i is than j.
        weights: criteria weights in the order K1-K4, summing to 1: the principal eigenvector
            of ``matrix`` normalized to sum 1.
        lambda_max: principal eigenvalue of ``matrix`` (equal to 4 for a consistent matrix).
        ci: consistency index ``(lambda_max - n) / (n - 1)``.
        cr: consistency ratio ``ci / RANDOM_INDEX[n]``.
    """

    def __init__(self, matrix: np.ndarray) -> None:
        # A copy, so that editing the matrix later cannot change the computed weights or the
        # caller's array (e.g. one of PROFILES).
        matrix = _read_only(np.array(matrix, dtype=float))
        n = len(CRITERIA)
        if matrix.shape != (n, n):
            raise ValueError(f"matrix must be {n} x {n}")
        if (matrix <= 0).any():
            raise ValueError("matrix entries must be positive")
        if not np.allclose(np.diag(matrix), 1.0):
            raise ValueError("matrix diagonal must be ones")
        if not np.allclose(matrix * matrix.T, 1.0):
            raise ValueError("matrix must be reciprocal: matrix[j, i] == 1 / matrix[i, j]")
        tolerance = 1e-9
        if (matrix < SAATY_MIN - tolerance).any() or (matrix > SAATY_MAX + tolerance).any():
            raise ValueError("matrix entries must be on the Saaty scale 1/9-9")
        self.matrix = matrix

        eigenvalues, eigenvectors = np.linalg.eig(matrix)
        principal = int(np.argmax(eigenvalues.real))
        vector = np.abs(eigenvectors[:, principal].real)
        self.weights = vector / vector.sum()
        self.lambda_max = float(eigenvalues[principal].real)
        # A consistent matrix gives lambda_max == n up to rounding, never below it.
        self.ci = max(0.0, (self.lambda_max - n) / (n - 1))
        self.cr = self.ci / RANDOM_INDEX[n]

    @property
    def is_consistent(self) -> bool:
        """True when ``cr`` is below ``CR_THRESHOLD``."""
        return self.cr < CR_THRESHOLD

    def worst_pair(self) -> tuple[int, float]:
        """The comparison that departs most from the weights, a hint for an inconsistent matrix.

        For each pair (Ki, Kj) of ``PAIRS`` the departure is ``|ln(a_ij * w_j / w_i)|``, where
        ``a_ij`` is the comparison and ``w`` the weights, so a comparison twice as large and
        one twice as small as ``w_i / w_j`` count the same. Returns the index in ``PAIRS`` of
        the largest departure and ``w_i / w_j``, the comparison that agrees with the weights.
        Replacing the comparison with this value usually lowers ``cr``.
        """
        index = {code: i for i, code in enumerate(CRITERIA)}
        departures = []
        for first, second in PAIRS:
            i, j = index[first], index[second]
            consistent = self.weights[i] / self.weights[j]
            departures.append((abs(np.log(self.matrix[i, j] / consistent)), consistent))
        worst = max(range(len(PAIRS)), key=lambda k: departures[k][0])
        return worst, float(departures[worst][1])

    def revision(self) -> tuple[int, float]:
        """``worst_pair`` with the suggested comparison on ``SAATY_SCALE``.

        Returns the index in ``PAIRS`` of the comparison to revise and the scale value closest
        to the consistent one, at least one step away from the current comparison
        (``saaty_towards``).
        """
        worst, consistent = self.worst_pair()
        first, second = PAIRS[worst]
        index = {code: i for i, code in enumerate(CRITERIA)}
        current = float(self.matrix[index[first], index[second]])
        return worst, saaty_towards(current, consistent)

    @classmethod
    def from_comparisons(cls, comparisons: Sequence[float]) -> "Ahp":
        """Build from the 6 pairwise comparisons in ``PAIRS`` order (see ``comparison_matrix``)."""
        return cls(comparison_matrix(comparisons))

    @classmethod
    def from_profile(cls, name: str) -> "Ahp":
        """Build from one of ``PROFILES`` (``cautious``, ``balanced``, ``growth``)."""
        return cls(PROFILES[name])


class Ranker:
    """Weighted-sum ranking of alternatives scored on criteria K1-K4.

    Every criterion is min-max normalized across the alternatives to 0-1, where 1 is the best
    value: ``(x - min) / (max - min)`` for maximized criteria and ``(max - x) / (max - min)``
    for minimized ones. A criterion on which all alternatives are equal (up to a relative
    difference of ``CONSTANT_RTOL``, i.e. float rounding) does not discriminate and gives
    every alternative 1. The score is the weighted sum of the normalized values.

    Attributes:
        weights: criteria weights in the order K1-K4, summing to 1 (e.g. ``Ahp.weights``).
        mdd_limit: investor's maximum drawdown limit as a fraction, ``None`` when not set.
    """

    def __init__(self, weights: np.ndarray, mdd_limit: float | None = None) -> None:
        weights = np.asarray(weights, dtype=float)
        if weights.shape != (len(CRITERIA),):
            raise ValueError(f"weights must have {len(CRITERIA)} values")
        if (weights < 0).any():
            raise ValueError("weights must be non-negative")
        if not np.isclose(weights.sum(), 1.0):
            raise ValueError("weights must sum to 1")
        self.weights = weights
        self.mdd_limit = mdd_limit

    def normalize(self, results: pd.DataFrame) -> pd.DataFrame:
        """Criteria ``K1``-``K4`` of ``results`` normalized to 0-1, 1 being the best value."""
        missing = [code for code in CRITERIA if code not in results.columns]
        if missing:
            raise ValueError(f"results lack columns: {', '.join(missing)}")
        criteria = results[list(CRITERIA)].astype(float)
        if criteria.isna().any().any():
            raise ValueError("results contain missing criteria values")
        low, high = criteria.min(), criteria.max()
        spread = high - low
        normalized = pd.DataFrame(index=criteria.index, columns=criteria.columns, dtype=float)
        for code, direction in CRITERIA.items():
            if np.isclose(high[code], low[code], rtol=CONSTANT_RTOL, atol=0.0):
                normalized[code] = 1.0
            elif direction == "max":
                normalized[code] = (criteria[code] - low[code]) / spread[code]
            else:
                normalized[code] = (high[code] - criteria[code]) / spread[code]
        return normalized

    def rank(self, results: pd.DataFrame) -> pd.DataFrame:
        """Rank alternatives by the weighted sum of their normalized criteria.

        ``results`` has one row per alternative (index A0-A3) and the columns ``K1``-``K4``,
        i.e. ``VariantResult.criteria()`` of each rule (medians of K1 and K2, means of K3 and
        K4). Returns a DataFrame with the same index and the columns ``score`` (0-1, higher is
        better), ``rank`` (1 is the best, equal scores share a rank) and ``mdd_breach`` (K2
        above ``mdd_limit``), sorted by ``rank``. The breach is only a warning and does not
        change the score.
        """
        normalized = self.normalize(results)
        score = normalized.to_numpy() @ self.weights
        if self.mdd_limit is None:
            breach = pd.Series(False, index=results.index)
        else:
            breach = results["K2"].astype(float) > self.mdd_limit
        ranking = pd.DataFrame({"score": score}, index=results.index)
        # Rounding keeps alternatives that differ only by float noise on the same rank.
        ranking["rank"] = ranking["score"].round(12).rank(method="min", ascending=False)
        ranking["rank"] = ranking["rank"].astype(int)
        ranking["mdd_breach"] = breach.astype(bool)
        return ranking.sort_values("rank", kind="stable")
