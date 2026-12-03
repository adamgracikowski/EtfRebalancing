"""Monte Carlo scenarios of future monthly returns (moving block bootstrap)."""

import numpy as np
import pandas as pd

from swd.model import ASSETS


class MonteCarlo:
    """Generator of return paths resampled from historical monthly returns.

    Paths are built with the moving block bootstrap (Kunsch, 1989): every path is a sequence
    of blocks of ``block`` consecutive historical months, each block starting at a month drawn
    uniformly with replacement from all ``len(returns) - block + 1`` possible starts. Blocks
    are concatenated and the result is cut to ``months``. A block keeps the dependence between
    neighbouring months and the joint moves of the three asset classes, since whole rows of
    history are copied. Months near the start and the end of the history fall into fewer
    blocks than the others, a known property of this variant.

    The same instance (same ``seed``) gives the same paths on every call, so all four rules
    can be evaluated on identical scenarios.

    Attributes:
        n: number of paths.
        block: length in months of the resampled blocks of history.
        months: length of each path in months.
        seed: seed of the random generator.
    """

    def __init__(self, n: int = 500, block: int = 12, months: int = 180, seed: int = 42) -> None:
        if n <= 0 or block <= 0 or months <= 0:
            raise ValueError("n, block and months must be positive")
        self.n = n
        self.block = block
        self.months = months
        self.seed = seed

    def sample_indices(self, history_length: int) -> np.ndarray:
        """Row positions in a history of ``history_length`` months used by the paths.

        Returns an integer array of shape ``(n, months)``: row ``i`` lists the historical
        months of path ``i`` in order. Raises ``ValueError`` when the history is shorter than
        one block.
        """
        if history_length < self.block:
            raise ValueError(
                f"history of {history_length} months is shorter than one block ({self.block})"
            )
        rng = np.random.default_rng(self.seed)
        blocks_per_path = -(-self.months // self.block)  # ceiling division
        starts = rng.integers(0, history_length - self.block + 1, size=(self.n, blocks_per_path))
        offsets = np.arange(self.block)
        indices = (starts[:, :, None] + offsets).reshape(self.n, -1)
        return indices[:, : self.months]

    def paths(self, returns: pd.DataFrame) -> list[pd.DataFrame]:
        """Return ``n`` paths of ``months`` monthly returns in the format of ``returns``.

        Every path is indexed by the month-end dates that follow the last month of
        ``returns`` and has the columns ``ASSETS``.
        """
        data = returns[list(ASSETS)].to_numpy()
        indices = self.sample_indices(len(data))
        start = returns.index[-1] + pd.offsets.MonthEnd(1)
        dates = pd.date_range(start, periods=self.months, freq="ME", name="date")
        return [pd.DataFrame(data[rows], index=dates, columns=list(ASSETS)) for rows in indices]
