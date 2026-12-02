"""Command ``swd-download``: download market data and write ``prices.csv`` and ``returns.csv``."""

import argparse
from datetime import date
from pathlib import Path

from swd.data import DEFAULT_RETURNS_PATH
from swd.marketdata.builder import TICKERS, MarketDataBuilder
from swd.marketdata.nbp import NbpRates
from swd.marketdata.yahoo import YahooPrices


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="swd-download",
        description=(
            "Download month-end prices of "
            + ", ".join(f"{ticker} ({asset})" for asset, ticker in TICKERS.items())
            + " from Yahoo Finance and the NBP USD/PLN rate, then write prices.csv and"
            " returns.csv (monthly returns in PLN)."
        ),
    )
    parser.add_argument(
        "--start",
        type=date.fromisoformat,
        help="first month end to include, YYYY-MM-DD (default: first month with all funds)",
    )
    parser.add_argument(
        "--end",
        type=date.fromisoformat,
        help="last day to include, YYYY-MM-DD (default and maximum: last complete month end)",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_RETURNS_PATH.parent,
        help="output directory (default: %(default)s)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Run the download with the command line arguments ``argv`` (``sys.argv`` when None)."""
    args = parse_args(argv)
    data = MarketDataBuilder(YahooPrices(), NbpRates()).build(args.start, args.end)
    prices_path, returns_path = data.save(args.out_dir)
    returns = data.returns()
    print(
        f"{len(returns)} monthly returns from {returns.index[0]:%Y-%m} to "
        f"{returns.index[-1]:%Y-%m}, saved {prices_path.as_posix()} and "
        f"{returns_path.as_posix()}"
    )
