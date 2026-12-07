"""Historical scenarios: rules A0-A3 run from a fixed month before a market crisis."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd

from swd.metrics import Evaluator
from swd.model import Params, Rule
from swd.results import History
from swd.rules import make_rule
from swd.simulate import PortfolioSimulator, Simulator


@dataclass(frozen=True)
class Scenario:
    """A window of historical returns starting before a market crisis.

    Attributes:
        key: identifier used in file names and text keys, e.g. ``crisis_2008``.
        start: first simulated month as ``YYYY-MM``; the initial capital is invested at the
            start of this month.
        months: number of simulated months.
    """

    key: str
    start: str
    months: int = 60

    def window(self, returns: pd.DataFrame) -> pd.DataFrame:
        """Rows of ``returns`` from ``start`` on, ``months`` of them.

        Raises ``ValueError`` when ``returns`` does not cover the whole window.
        """
        first = pd.Period(self.start, freq="M").to_timestamp(how="end").normalize()
        window = returns.loc[returns.index >= first].iloc[: self.months]
        if len(window) < self.months or window.index[0] != first:
            raise ValueError(
                f"returns do not cover {self.months} months from {self.start} ({self.key})"
            )
        return window


SCENARIOS: tuple[Scenario, ...] = (
    Scenario("crisis_2008", "2007-10"),
    Scenario("pandemic_2020", "2020-01"),
    Scenario("decline_2022", "2021-12"),
)
"""Starts before the 2008 financial crisis, the 2020 pandemic and the 2022 declines."""


@dataclass(frozen=True, eq=False)
class ScenarioResult:
    """Histories and measures of rules A0-A3 in one scenario.

    Attributes:
        scenario: the scenario.
        histories: history of each rule.
        table: one row per rule code with the measures of ``Metrics.as_series`` (``K1``-``K4``,
            ``cagr``, ``sharpe``, ``tax``, ``commission``) and ``contributions``, the money
            paid in over the window in PLN.
    """

    scenario: Scenario
    histories: dict[Rule, History]
    table: pd.DataFrame


class ScenarioRunner:
    """Runs every rule over the window of a scenario and evaluates the histories.

    Attributes:
        params: parameters of the simulations.
        simulator: simulator built from ``params`` (``PortfolioSimulator`` by default).
    """

    def __init__(
        self,
        params: Params,
        simulator: Callable[[Params], Simulator] = PortfolioSimulator,
    ) -> None:
        self.params = params
        self.simulator = simulator(params)

    def run(self, returns: pd.DataFrame, scenario: Scenario) -> ScenarioResult:
        """Simulate A0-A3 over ``scenario.window(returns)`` and evaluate them."""
        window = scenario.window(returns)
        evaluator = Evaluator(self.params)
        contributions = float(np.sum(evaluator.contributions(len(window))))
        histories = {}
        rows = {}
        for code in Rule:
            history = self.simulator.run(window, make_rule(code, self.params))
            histories[code] = history
            row = evaluator.evaluate(history).as_series()
            row["contributions"] = contributions
            rows[code.value] = row
        table = pd.DataFrame(rows).T
        table.index.name = "rule"
        return ScenarioResult(scenario, histories, table)


def scenario_summary(results: list[ScenarioResult]) -> pd.DataFrame:
    """Measures of all scenarios in one table.

    Returns a DataFrame with one row per scenario and rule and the columns ``scenario``,
    ``rule``, ``start``, ``end`` (first and last simulated month, ``YYYY-MM``) followed by the
    columns of ``ScenarioResult.table``.
    """
    parts = []
    for result in results:
        dates = next(iter(result.histories.values())).frame.index
        part = result.table.reset_index()
        part.insert(0, "scenario", result.scenario.key)
        part.insert(2, "start", f"{dates[0]:%Y-%m}")
        part.insert(3, "end", f"{dates[-1]:%Y-%m}")
        parts.append(part)
    return pd.concat(parts, ignore_index=True)
