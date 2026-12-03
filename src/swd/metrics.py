"""Evaluation of a simulated history with criteria K1-K4 and informative measures."""

import math

import numpy as np
import pandas as pd

from swd.model import ASSETS, Params
from swd.results import History, Metrics


def irr(flows: np.ndarray, final: float) -> float:
    """Monthly internal rate of return of contributions and a final value.

    ``flows[k]`` is the amount paid in at the start of month ``k`` (``k = 0, ..., T - 1``) and
    ``final`` the value received at the end of month ``T - 1``, i.e. at time ``T``. Returns the
    monthly rate ``r`` solving ``final = sum_k flows[k] * (1 + r) ** (T - k)``. The right-hand
    side grows with ``r``, so the root is unique and found by bisection, stopped when the
    interval no longer shrinks in floating point. Returns -1.0 when ``final`` is not
    positive and NaN when nothing was paid in or ``final`` is not finite.
    """
    flows = np.asarray(flows, dtype=float)
    if flows.sum() <= 0 or not math.isfinite(final):
        return math.nan
    if final <= 0:
        return -1.0
    exponents = len(flows) - np.arange(len(flows))

    def surplus(rate: float) -> float:
        return float((flows * (1 + rate) ** exponents).sum() - final)

    low, high = -0.999999, 1.0
    while surplus(high) < 0:
        high *= 2
    for _ in range(200):
        middle = (low + high) / 2
        if middle in (low, high):
            break
        if surplus(middle) < 0:
            low = middle
        else:
            high = middle
    return (low + high) / 2


class Evaluator:
    """Computes ``Metrics`` of histories simulated with the given parameters.

    Contributions distort measures computed on the portfolio value, because money paid in
    raises the value without any return. K2 and the Sharpe ratio are therefore computed on
    time-weighted monthly returns, which remove the contributions:
    ``r_t = value_t / (value_{t-1} + c_t) - 1``, where ``c_t`` is the contribution paid at the
    start of month ``t`` (``initial_capital`` in the first month, ``monthly_contribution``
    afterwards) and ``value_{-1} = 0``. Compounding these returns gives the value of one unit
    of the portfolio, starting at 1.
    """

    def __init__(self, params: Params) -> None:
        self.params = params

    def contributions(self, months: int) -> np.ndarray:
        """Amounts paid in at the start of each of ``months`` months, in PLN."""
        flows = np.full(months, self.params.monthly_contribution, dtype=float)
        if months:
            flows[0] = self.params.initial_capital
        return flows

    def period_returns(self, history: History) -> pd.Series:
        """Time-weighted monthly returns of ``history`` (see the class docstring).

        Returns a Series indexed like ``history.frame``. A month that starts with nothing
        invested and nothing paid in has no return and is NaN.
        """
        value = history.frame["value"].to_numpy(dtype=float)
        previous = np.concatenate([[0.0], value[:-1]])
        base = previous + self.contributions(len(value))
        with np.errstate(divide="ignore", invalid="ignore"):
            returns = np.where(base > 0, value / base - 1, np.nan)
        return pd.Series(returns, index=history.frame.index, name="return")

    def unit_value(self, history: History) -> pd.Series:
        """Value of one portfolio unit, starting at 1 before the first month.

        Returns a Series with one value per month of ``history`` (end of the month).
        """
        return (1 + self.period_returns(history).fillna(0.0)).cumprod().rename("unit_value")

    def max_drawdown(self, history: History) -> float:
        """K2: largest relative fall of the unit value from its earlier peak, as a fraction.

        ``MDD = max_t (1 - U_t / max_{s <= t} U_s)`` with ``U`` the unit value. The peak
        includes the starting value 1, so a loss in the first months counts as a drawdown
        of the money paid in.
        """
        unit = np.concatenate([[1.0], self.unit_value(history).to_numpy()])
        return float((1 - unit / np.maximum.accumulate(unit)).max())

    def mean_drift(self, history: History) -> float:
        """K3: mean over months of the largest absolute deviation of a weight from its target.

        ``Drift_t = max_j |w_{j,t} - w*_j|`` with the end-of-month weights of the ETF holdings
        (without cash). A month with nothing invested has all weights zero, so its drift is
        the largest target weight.
        """
        weights = history.frame[[f"w_{asset}" for asset in ASSETS]].to_numpy(dtype=float)
        target = np.asarray(self.params.target_weights, dtype=float)
        return float(np.abs(weights - target).max(axis=1).mean())

    def cagr(self, history: History) -> float:
        """Annual money-weighted rate of return after costs and liquidation tax.

        The internal rate of return (``irr``) of the contributions and the final ``net_value``,
        compounded to a year: ``(1 + r) ** 12 - 1``. NaN when nothing was paid in.
        """
        frame = history.frame
        monthly = irr(self.contributions(len(frame)), float(frame["net_value"].iloc[-1]))
        return monthly if math.isnan(monthly) else (1 + monthly) ** 12 - 1

    def sharpe(self, history: History) -> float:
        """Annualized Sharpe ratio of the time-weighted monthly returns.

        ``sqrt(12) * mean(r - rf) / std(r - rf)``, with ``rf`` the monthly equivalent
        ``(1 + risk_free_rate) ** (1 / 12) - 1`` and the sample standard deviation. NaN when
        there are fewer than two returns or they do not vary.
        """
        returns = self.period_returns(history).dropna().to_numpy()
        monthly_rf = (1 + self.params.risk_free_rate) ** (1 / 12) - 1
        excess = returns - monthly_rf
        if len(excess) < 2:
            return math.nan
        std = excess.std(ddof=1)
        # Constant returns give a standard deviation of float noise, not a meaningful ratio.
        if not np.isfinite(std) or std < 1e-12:
            return math.nan
        return float(math.sqrt(12) * excess.mean() / std)

    def evaluate(self, history: History) -> Metrics:
        """Return criteria K1-K4 and informative measures of ``history``.

        K1 is the final ``net_value`` (after costs and the tax a liquidation would cost), K2
        ``max_drawdown``, K3 ``mean_drift``, K4 the number of trades divided by the length in
        years, tax and commission the totals of their columns, CAGR ``cagr`` and the Sharpe
        ratio ``sharpe``.
        """
        frame = history.frame
        return Metrics(
            k1=float(frame["net_value"].iloc[-1]),
            k2=self.max_drawdown(history),
            k3=self.mean_drift(history),
            k4=float(frame["trades"].sum() / history.years),
            cagr=float(self.cagr(history)),
            sharpe=self.sharpe(history),
            tax=float(frame["tax"].sum()),
            commission=float(frame["commission"].sum()),
        )
