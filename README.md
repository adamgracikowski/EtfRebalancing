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

The application opens in Polish. Switch the language at the top of the sidebar or open it with `?lang=en` in the URL. The widget theme is set in `.streamlit/config.toml`, the chart colors in `src/swd/ui/theme.py`. It reads monthly returns from `data/returns.csv` and falls back to synthetic returns when the file is missing.

- Sidebar: simulation parameters (capital, contribution, horizon, target weights, account type, A2 threshold, transaction costs) take effect after **Recompute**. Everything in the main area applies at once.
- **Preferences** tab: a ready-made investor profile or 6 pairwise comparisons on the Saaty scale and the optional drawdown limit, with the AHP weights and the consistency ratio (CR). For CR of 0.10 or more the app names the comparison to revise.
- **Results** tab: net value of A0-A3 (median and 10-90 percentile band), criteria K1-K4 and their distribution across Monte Carlo paths.
- **Ranking** tab: weighted-sum ranking, contribution of each criterion to the score and the drawdown limit flag.

Every **Recompute** with new parameters simulates the four rules on 500 Monte Carlo paths with the tax- and cost-aware engine, one rule per worker process: about 4-5 s, plus about a second for starting the workers after the server starts. Parameters computed before are read from the cache at once.

After changing code in `src/swd/`, restart the server: Streamlit reloads `app.py` only.

To evaluate the rules outside the application (e.g. in experiment scripts), use `swd.run_variants`:

```python
from swd import Params, load_returns, process_pool, run_variants

if __name__ == "__main__":  # worker processes import this script again
    returns = load_returns()
    with process_pool() as pool:
        results = run_variants(returns, Params(delta=0.03), executor=pool)
    print(results["A2"].criteria())
```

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
src/swd/             package: model, data, rules, simulation, Monte Carlo, metrics, AHP,
                     pipeline (rules evaluated on Monte Carlo paths, in parallel)
src/swd/ui/          display layer of the app: labels, number formatting, tables, charts
src/swd/marketdata/  market data download (swd-download)
tests/               pytest tests (tests/ui/ for src/swd/ui/)
data/                market data (prices.csv, returns.csv)
docs/                LaTeX documents
notes/               roadmap and step plans
```
