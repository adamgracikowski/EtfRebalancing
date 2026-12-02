# EtfRebalancing
Decision Support System for selecting an optimal ETF portfolio rebalancing strategy using tax-aware Monte Carlo simulations and AHP

## Setup

The project is managed with [uv](https://docs.astral.sh/uv/). uv downloads the Python version from `.python-version` and installs the `swd` package in editable mode.

```bash
uv sync
```

## Running the application

```bash
uv run streamlit run app.py
```

The application opens in Polish. Switch the language in the sidebar or open it with `?lang=en` in the URL. It reads monthly returns from `data/returns.csv` and falls back to synthetic returns when the file is missing.

## Market data

`data/` holds month-end market data:

- `prices.csv` (from November 2004): prices adjusted for dividends (USD) of the funds IOO (stocks), AGG (bonds) and GLD (gold) from Yahoo Finance, and the NBP average USD/PLN rate (`usdpln`),
- `returns.csv` (from December 2004, the first month of prices has no return): simple monthly returns in PLN (`date,stocks,bonds,gold`), the input of the simulation.

Download them again up to the last complete month with:

```bash
uv run swd-download                       # options: --start, --end, --out-dir
```

Yahoo Finance recomputes adjusted prices after every dividend, so a new download differs slightly from the committed files.

## Development

```bash
uv run pytest               # tests
uv run ruff check           # lint
uv run ruff format          # format (use --check to only verify)
```

Add dependencies with `uv add <package>` (or `uv add --dev <package>` for tools) and commit `pyproject.toml` together with `uv.lock`.

## Layout

```
app.py               Streamlit application
src/swd/             package: model, data, rules, simulation, Monte Carlo, metrics, AHP
src/swd/marketdata/  market data download (swd-download)
tests/               pytest tests
data/                market data (prices.csv, returns.csv)
docs/                LaTeX documents
notes/               roadmap and step plans
```
