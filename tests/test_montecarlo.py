import numpy as np
import pandas as pd
import pytest

from swd import ASSETS, MonteCarlo, synthetic_returns


@pytest.fixture
def history():
    return synthetic_returns(months=60, seed=11)


def block_starts(row: np.ndarray, block: int) -> np.ndarray:
    return row[::block]


def test_indices_shape_and_range():
    indices = MonteCarlo(n=7, block=12, months=30, seed=1).sample_indices(50)
    assert indices.shape == (7, 30)
    assert indices.min() >= 0
    assert indices.max() <= 49


@pytest.mark.parametrize(("block", "months"), [(12, 36), (12, 30), (5, 23), (1, 10)])
def test_paths_are_made_of_consecutive_months_within_blocks(block, months):
    indices = MonteCarlo(n=20, block=block, months=months, seed=3).sample_indices(40)
    for row in indices:
        for k in range(1, months):
            if k % block:
                assert row[k] == row[k - 1] + 1
        assert (block_starts(row, block) <= 40 - block).all()


def test_every_block_start_is_reachable():
    # 20 months and blocks of 12 give 9 possible starts: 0, ..., 8.
    indices = MonteCarlo(n=2000, block=12, months=12, seed=0).sample_indices(20)
    starts = indices[:, 0]
    assert set(starts) == set(range(9))


def test_block_as_long_as_history_repeats_the_history():
    indices = MonteCarlo(n=3, block=10, months=25, seed=4).sample_indices(10)
    expected = np.tile(np.arange(10), 3)[:25]
    for row in indices:
        np.testing.assert_array_equal(row, expected)


def test_history_shorter_than_block_is_rejected():
    with pytest.raises(ValueError):
        MonteCarlo(n=2, block=12, months=24).sample_indices(11)


def test_paths_copy_whole_rows_of_history(history):
    monte_carlo = MonteCarlo(n=4, block=12, months=30, seed=8)
    paths = monte_carlo.paths(history)
    indices = monte_carlo.sample_indices(len(history))
    data = history[list(ASSETS)].to_numpy()
    for path, rows in zip(paths, indices, strict=True):
        np.testing.assert_array_equal(path.to_numpy(), data[rows])
        assert list(path.columns) == list(ASSETS)
        assert path.index.name == "date"
        assert path.index[0] == history.index[-1] + pd.offsets.MonthEnd(1)
        assert path.index.equals(pd.date_range(path.index[0], periods=30, freq="ME"))


def test_paths_preserve_cross_asset_correlation(history):
    # Whole rows are copied, so the pooled correlation of the paths stays close to the
    # correlation of the history.
    correlated = history.copy()
    correlated["bonds"] = 0.8 * correlated["stocks"] + 0.2 * correlated["bonds"]
    pooled = pd.concat(MonteCarlo(n=200, block=12, months=60, seed=2).paths(correlated))
    expected = correlated.corr().loc["stocks", "bonds"]
    assert pooled.corr().loc["stocks", "bonds"] == pytest.approx(expected, abs=0.05)


def test_same_seed_gives_same_paths_for_every_call(history):
    monte_carlo = MonteCarlo(n=5, block=12, months=24, seed=9)
    first, second = monte_carlo.paths(history), monte_carlo.paths(history)
    for a, b in zip(first, second, strict=True):
        pd.testing.assert_frame_equal(a, b)
