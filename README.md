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

The application opens in Polish. Switch the language in the sidebar or open it with `?lang=en` in the URL. Until `data/returns.csv` exists, it runs on synthetic returns.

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
tests/               pytest tests
data/                market data (returns.csv)
docs/                LaTeX documents
notes/               roadmap and step plans
```
