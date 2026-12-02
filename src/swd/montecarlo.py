"""Monte Carlo scenarios of future monthly returns."""

import numpy as np
import pandas as pd

from swd.model import ASSETS


class MonteCarlo:
    """Generator of return paths resampled from historical monthly returns.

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

    def paths(self, returns: pd.DataFrame) -> list[pd.DataFrame]:
        """Return ``n`` paths of ``months`` monthly returns in the format of ``returns``.

        Every path is indexed by the month-end dates that follow the last month of
        ``returns`` and has the columns ``ASSETS``.

        Stub: draws single months with replacement and ignores ``block``.
        """
        rng = np.random.default_rng(self.seed)
        data = returns[list(ASSETS)].to_numpy()
        start = returns.index[-1] + pd.offsets.MonthEnd(1)
        dates = pd.date_range(start, periods=self.months, freq="ME", name="date")
        result = []
        for _ in range(self.n):
            rows = rng.integers(0, len(data), size=self.months)
            result.append(pd.DataFrame(data[rows], index=dates, columns=list(ASSETS)))
        return result
