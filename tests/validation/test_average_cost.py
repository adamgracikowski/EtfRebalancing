import pandas as pd
import pytest

from swd import ASSETS, Calendar, Params, PortfolioSimulator


def test_partial_sale_after_two_purchases_is_taxed_at_average_cost():
    """Stocks bought twice at different prices, then partly sold in the January rebalance.

    November: 60 000 / 30 000 / 10 000 PLN at price 1, stocks gain 50% (90 000 PLN).
    December: the 10 000 PLN contribution buys 6 000 PLN of stocks at price 1.5, so stocks are
    96 000 PLN with a cost of 66 000 PLN. January: with another 10 000 PLN the total is
    150 000 PLN and A1 sells 6 000 PLN of stocks. Average cost: the sold part costs
    66 000 * 6 / 96 = 4 125 PLN, so the gain is 1 875 PLN and the tax 356.25 PLN (FIFO would
    sell units from the first purchase at cost 4 000 PLN and pay 380 PLN). The sale and the
    contribution fund 15 643.75 PLN of purchases of bonds and gold (12 000 and 4 000 PLN
    intended, scaled down). Afterwards stocks hold 90 000 PLN at a cost of 61 875 PLN, bonds
    and gold sit at cost, so liquidation would cost 0.19 * 28 125 = 5 343.75 PLN.
    """
    params = Params(
        initial_capital=100_000.0,
        monthly_contribution=10_000.0,
        commission_rate=0.0,
        commission_min=0.0,
        min_trade=0.0,
        tax_rate=0.19,
    )
    dates = pd.date_range("2024-11-30", periods=3, freq="ME", name="date")
    returns = pd.DataFrame(
        [(0.5, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)], index=dates, columns=list(ASSETS)
    )
    frame = PortfolioSimulator(params).run(returns, Calendar()).frame

    assert frame["tax"].tolist() == pytest.approx([0.0, 0.0, 356.25])
    assert frame["value"].iloc[2] == pytest.approx(150_000.0 - 356.25)
    assert frame["w_stocks"].iloc[2] == pytest.approx(90_000.0 / (150_000.0 - 356.25))
    assert frame["net_value"].iloc[2] == pytest.approx(150_000.0 - 356.25 - 5_343.75)
