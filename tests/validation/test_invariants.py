import dataclasses

import pytest

from swd import MonteCarlo, Params, PortfolioSimulator, Rule, load_returns, make_rule
from swd.validation import INVARIANTS, InvariantAudit, check_history


@pytest.fixture(scope="module")
def paths():
    return MonteCarlo(n=8, months=60, seed=7).paths(load_returns())


def test_audit_finds_no_violations_with_default_params(paths):
    table = InvariantAudit(Params()).run(paths)
    assert list(table.index) == list(INVARIANTS)
    assert list(table.columns) == [code.value for code in Rule]
    assert (table == 0).all().all()


def test_audit_finds_no_violations_on_ike_account(paths):
    table = InvariantAudit(Params(tax_rate=0.0)).run(paths, rules=[Rule.A1, Rule.A2])
    assert list(table.columns) == ["A1", "A2"]
    assert (table == 0).all().all()


@pytest.mark.parametrize(
    ("column", "value", "broken"),
    [
        ("cash", -1.0, "cash_non_negative"),
        ("net_value", 1e12, "net_value_at_most_value"),
        ("w_gold", 0.5, "weights_sum_to_one"),
        ("commission", -1.0, "flows_non_negative"),
        ("tax", 10.0, "no_tax_without_sales"),
    ],
)
def test_check_history_detects_a_broken_month(paths, column, value, broken):
    params = Params()
    history = PortfolioSimulator(params).run(paths[0], make_rule(Rule.A0, params))
    assert all(check_history(history, params).values())

    frame = history.frame.copy()
    frame.iloc[5, frame.columns.get_loc(column)] = value
    result = check_history(dataclasses.replace(history, frame=frame), params)
    assert not result[broken]
