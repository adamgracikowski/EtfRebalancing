import pandas as pd
import pytest

from swd import Params, Rule, load_returns, synthetic_returns
from swd.validation import SCENARIOS, Scenario, ScenarioRunner, scenario_summary


def test_scenarios_fit_into_market_data():
    returns = load_returns()
    windows = {s.key: s.window(returns) for s in SCENARIOS}
    assert {key: (f"{w.index[0]:%Y-%m}", f"{w.index[-1]:%Y-%m}") for key, w in windows.items()} == {
        "crisis_2008": ("2007-10", "2012-09"),
        "pandemic_2020": ("2020-01", "2024-12"),
        "decline_2022": ("2021-12", "2026-11"),
    }
    assert all(len(w) == 60 for w in windows.values())


def test_window_rejects_returns_that_do_not_cover_it():
    returns = synthetic_returns(months=24, start="2020-01-31")
    with pytest.raises(ValueError, match="do not cover"):
        Scenario("late", "2021-06", months=12).window(returns)
    with pytest.raises(ValueError, match="do not cover"):
        Scenario("early", "2019-12", months=12).window(returns)


def test_runner_evaluates_every_rule_on_the_window():
    params = Params()
    returns = synthetic_returns(months=48, start="2020-01-31")
    scenario = Scenario("test", "2021-01", months=24)
    result = ScenarioRunner(params).run(returns, scenario)

    assert list(result.histories) == list(Rule)
    for history in result.histories.values():
        assert len(history.frame) == 24
        assert history.frame.index[0] == pd.Timestamp("2021-01-31")
    assert list(result.table.index) == [code.value for code in Rule]
    assert (result.table["contributions"] == 100_000 + 23 * 1_000).all()
    for code, history in result.histories.items():
        assert result.table.at[code.value, "K1"] == history.frame["net_value"].iloc[-1]


def test_summary_stacks_scenarios_with_their_months():
    params = Params()
    returns = synthetic_returns(months=48, start="2020-01-31")
    runner = ScenarioRunner(params)
    results = [
        runner.run(returns, Scenario("first", "2020-01", months=12)),
        runner.run(returns, Scenario("second", "2021-06", months=12)),
    ]
    summary = scenario_summary(results)
    assert list(summary.columns[:4]) == ["scenario", "rule", "start", "end"]
    assert len(summary) == 8
    second = summary[summary["scenario"] == "second"]
    assert second["rule"].tolist() == ["A0", "A1", "A2", "A3"]
    assert set(second["start"]) == {"2021-06"}
    assert set(second["end"]) == {"2022-05"}
