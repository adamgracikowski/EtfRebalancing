import pytest

from swd import Params, synthetic_returns
from swd.validation import FIGURE_FORMATS, Scenario, ScenarioRunner, save_figure, scenario_figure
from swd.validation.plots import FIGURE_WIDTH_CM


def test_scenario_figure_has_two_panels_and_is_saved_in_every_format(tmp_path):
    params = Params()
    returns = synthetic_returns(months=24, start="2007-10-31")
    result = ScenarioRunner(params).run(returns, Scenario("crisis_2008", "2007-10", months=24))
    figure = scenario_figure(result, params, lang="en")

    value_axis, drawdown_axis = figure.axes
    assert value_axis.get_title() == ""
    assert figure.get_figwidth() == pytest.approx(FIGURE_WIDTH_CM / 2.54)
    assert value_axis.yaxis.label.get_fontname() == "Latin Modern Roman"
    assert len(value_axis.get_lines()) == 5  # A0-A3 and the sum of contributions
    assert len(drawdown_axis.get_lines()) == 4
    for line in drawdown_axis.get_lines():
        assert (line.get_ydata() <= 0).all()

    paths = save_figure(figure, tmp_path / "out" / "crisis_2008")
    assert [p.suffix for p in paths] == [f".{fmt}" for fmt in FIGURE_FORMATS]
    assert all(p.stat().st_size > 0 for p in paths)
