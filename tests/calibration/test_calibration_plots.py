import pytest

from swd import PROFILES, MonteCarlo, Params, synthetic_returns
from swd.calibration import (
    FIGURE_FORMATS,
    FIGURE_WIDTH_CM,
    ahp_figure,
    ahp_sensitivity,
    calibrate_delta,
    costs_tax_figure,
    costs_tax_sensitivity,
    delta_figure,
    k4_figure,
    k4_sensitivity,
    save_figure,
)


@pytest.mark.parametrize("lang", ("pl", "en"))
def test_calibration_figures_render_and_save_in_report_style(tmp_path, lang):
    params = Params()
    returns = synthetic_returns(months=48, seed=13)
    mc = MonteCarlo(n=3, block=12, months=24, seed=42)

    cost_tax = costs_tax_sensitivity(returns, params, montecarlo=mc)
    by_account = {
        "regular": cost_tax.evaluations["regular_commission"],
        "ike": cost_tax.evaluations["ike_commission"],
    }
    delta_res = calibrate_delta(
        returns,
        params,
        deltas=(0.03, 0.05, 0.10),
        candidates=(0.03, 0.05, 0.10),
        montecarlo=mc,
        baseline_by_account=by_account,
    )
    ahp_df = ahp_sensitivity(by_account, mdd_limit=params.mdd_limit)
    k4_df = k4_sensitivity(by_account, mdd_limit=params.mdd_limit)

    figures = {
        "delta": (delta_figure(delta_res, lang=lang), 4),
        "costs_tax": (costs_tax_figure(cost_tax, lang=lang), len(PROFILES)),
        "ahp": (ahp_figure(ahp_df, lang=lang), len(PROFILES)),
        "k4": (k4_figure(k4_df, lang=lang), len(PROFILES)),
    }
    for name, (fig, expected_axes) in figures.items():
        assert len(fig.axes) == expected_axes
        assert fig.get_figwidth() == pytest.approx(FIGURE_WIDTH_CM / 2.54)
        assert fig.axes[0].yaxis.label.get_fontname() == "Latin Modern Roman"
        paths = save_figure(fig, tmp_path / lang / name)
        assert [p.suffix for p in paths] == [f".{fmt}" for fmt in FIGURE_FORMATS]
        assert all(p.stat().st_size > 0 for p in paths)
