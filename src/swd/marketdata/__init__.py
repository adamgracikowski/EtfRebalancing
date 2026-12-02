"""Download of market data: month-end fund prices, the USD/PLN rate and returns in PLN.

Not imported by ``swd`` itself, so the application does not load the network libraries.
Run ``uv run swd-download`` to write ``data/prices.csv`` and ``data/returns.csv``.
"""

from swd.marketdata.builder import TICKERS, MarketDataBuilder
from swd.marketdata.dataset import PRICES_FILE, RATE_COLUMN, RETURNS_FILE, MarketData
from swd.marketdata.nbp import NbpRates
from swd.marketdata.sources import PriceSource, RateSource
from swd.marketdata.yahoo import YahooPrices

__all__ = [
    "PRICES_FILE",
    "RATE_COLUMN",
    "RETURNS_FILE",
    "TICKERS",
    "MarketData",
    "MarketDataBuilder",
    "NbpRates",
    "PriceSource",
    "RateSource",
    "YahooPrices",
]
