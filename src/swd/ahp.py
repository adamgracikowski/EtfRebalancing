"""AHP weights of criteria K1-K4 and the weighted ranking of alternatives A0-A3."""

import numpy as np
import pandas as pd

from swd.model import CRITERIA

CR_THRESHOLD = 0.10
"""Pairwise comparisons with a consistency ratio at or above this value must be revised."""

PROFILES: dict[str, np.ndarray] = {
    "cautious": np.ones((4, 4)),
    "balanced": np.ones((4, 4)),
    "growth": np.ones((4, 4)),
}
"""Ready-made investor profiles: pairwise comparison matrices of K1-K4 on the Saaty scale.

Stub: every profile is the matrix of ones (all criteria equally important).
"""


class Ahp:
    """Criteria weights from a pairwise comparison matrix.

    Attributes:
        matrix: 4 x 4 reciprocal matrix on the Saaty scale (1-9), rows and columns in the order
            K1-K4, ``matrix[i, j]`` says how much more important criterion i is than j.
        weights: criteria weights in the order K1-K4, summing to 1.
        cr: consistency ratio of the matrix.

    Stub: weights are equal and ``cr`` is 0.
    """

    def __init__(self, matrix: np.ndarray) -> None:
        matrix = np.asarray(matrix, dtype=float)
        if matrix.shape != (len(CRITERIA), len(CRITERIA)):
            raise ValueError(f"matrix must be {len(CRITERIA)} x {len(CRITERIA)}")
        if (matrix <= 0).any():
            raise ValueError("matrix entries must be positive")
        self.matrix = matrix
        self.weights = np.full(len(CRITERIA), 1 / len(CRITERIA))
        self.cr = 0.0

    @property
    def is_consistent(self) -> bool:
        """True when ``cr`` is below ``CR_THRESHOLD``."""
        return self.cr < CR_THRESHOLD

    @classmethod
    def from_profile(cls, name: str) -> "Ahp":
        """Build from one of ``PROFILES`` (``cautious``, ``balanced``, ``growth``)."""
        return cls(PROFILES[name])


class Ranker:
    """Weighted-sum ranking of alternatives scored on criteria K1-K4.

    Attributes:
        weights: criteria weights in the order K1-K4, summing to 1 (e.g. ``Ahp.weights``).
        mdd_limit: investor's maximum drawdown limit as a fraction, ``None`` when not set.
    """

    def __init__(self, weights: np.ndarray, mdd_limit: float | None = None) -> None:
        weights = np.asarray(weights, dtype=float)
        if weights.shape != (len(CRITERIA),):
            raise ValueError(f"weights must have {len(CRITERIA)} values")
        if not np.isclose(weights.sum(), 1.0):
            raise ValueError("weights must sum to 1")
        self.weights = weights
        self.mdd_limit = mdd_limit

    def rank(self, results: pd.DataFrame) -> pd.DataFrame:
        """Rank alternatives by the weighted sum of their normalized criteria.

        ``results`` has one row per alternative (index A0-A3) and the columns ``K1``-``K4``,
        i.e. ``VariantResult.criteria()`` of each rule (medians of K1 and K2, means of K3 and
        K4). Returns a DataFrame with
        the same index and the columns ``score`` (0-1, higher is better), ``rank`` (1 is the
        best) and ``mdd_breach`` (K2 above ``mdd_limit``), sorted by ``rank``.

        Stub: every alternative gets the score 0.5 and ranks follow the input order.
        """
        missing = [code for code in CRITERIA if code not in results.columns]
        if missing:
            raise ValueError(f"results lack columns: {', '.join(missing)}")
        if self.mdd_limit is None:
            breach = pd.Series(False, index=results.index)
        else:
            breach = results["K2"] > self.mdd_limit
        ranking = pd.DataFrame(
            {
                "score": 0.5,
                "rank": range(1, len(results) + 1),
                "mdd_breach": breach.astype(bool),
            },
            index=results.index,
        )
        return ranking.sort_values("rank")
