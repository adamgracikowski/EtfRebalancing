"""Evaluation of a simulated history with criteria K1-K4 and informative measures."""

from swd.model import ASSETS, Params
from swd.results import History, Metrics


class Evaluator:
    """Computes ``Metrics`` of histories simulated with the given parameters."""

    def __init__(self, params: Params) -> None:
        self.params = params

    def evaluate(self, history: History) -> Metrics:
        """Return criteria K1-K4 and informative measures of ``history``.

        Stub: K1 is the last ``net_value``, K2 the maximum drawdown of ``value``, K3 the mean
        over months of the largest absolute weight deviation, K4 the trades per year, tax and
        commission the column sums. CAGR and the Sharpe ratio are 0.
        """
        frame = history.frame
        value = frame["value"]
        drawdown = (1 - value / value.cummax()).max()
        weights = frame[[f"w_{asset}" for asset in ASSETS]].to_numpy()
        drift = abs(weights - self.params.weights.to_numpy()).max(axis=1).mean()
        return Metrics(
            k1=float(frame["net_value"].iloc[-1]),
            k2=float(drawdown),
            k3=float(drift),
            k4=float(frame["trades"].sum() / history.years),
            cagr=0.0,
            sharpe=0.0,
            tax=float(frame["tax"].sum()),
            commission=float(frame["commission"].sum()),
        )
