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

## Engine validation

```bash
uv run swd-validate                       # options: --data-dir, --out-dir, --testfolio-dir, --paths
```

The command writes to `data/results/validation/`:

- `reference.csv`: differences between the simulator without costs and an independent reference implementation of rules A0-A3,
- `invariants.csv`: number of Monte Carlo paths (500, seed 42, default parameters) on which a simulated history breaks an invariant, e.g. negative cash or net value above value,
- `scenarios/summary.csv` and one figure per scenario (PNG and PDF): rules A0-A3 over 60 months from 2007-10 (2008 crisis), 2020-01 (pandemic) and 2021-12 (2022 declines) with the default parameters,
- `calculator/`: comparison without costs, in USD, with backtests of the [testfol.io](https://testfol.io) calculator stored in `data/validation/testfolio/` (daily values in `history.csv`, rebalancing and contribution dates in `events.json`, request parameters in `requests.json`): fund returns (`data.csv`), the simulator on the calculator's own returns (`engine.csv`), the application's rules on `data/prices.csv` (`end_to_end.csv`) and the relative difference of month-end values (`differences`).

## Calibration and sensitivity

```bash
uv run swd-calibrate                      # options: --data-dir, --out-dir, --paths, --seeds, --workers
```

The command repeats every analysis across five independent 500-path Monte Carlo seeds (`42, 7, 123, 2026, 9999`) and writes per-seed CSV tables, cross-seed count tables (`robustness_*.csv`), and report figures averaged across seeds (PNG and PDF) to `data/results/calibration/`:

- `delta_metrics.csv`, `delta_ranking.csv`, `robustness_delta_vs_a1.csv`, `robustness_delta_winners.csv` and `delta_calibration`: threshold calibration of A2 (`delta` of 3, 5 and 10 pp on a 2-15 pp grid) against A0, A1 and A3 on regular and IKE accounts,
- `costs_tax_metrics.csv`, `costs_tax_ranking.csv`, `robustness_costs_tax_winners.csv` and `costs_tax_sensitivity`: 2 x 2 sensitivity to capital gains tax (19% vs 0% IKE) and broker commissions (0.29% min 5 PLN vs 0%) across all three investor profiles,
- `ahp_weights.csv`, `robustness_ahp_changes.csv` and `ahp_sensitivity`: one-at-a-time ±10% perturbations of the AHP criterion weights in each profile,
- `seeds.csv`: regular-account criteria and rankings across the five Monte Carlo seeds,
- `k4_definitions.csv`, `robustness_k4_winners.csv` and `k4_sensitivity`: comparison of the problem-card K4 (all trades, including contribution purchases) with rebalancing-only trades and active allocation decisions.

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
src/swd/validation/  engine validation and historical scenarios (swd-validate)
src/swd/calibration/ threshold calibration and ranking sensitivity (swd-calibrate)
tests/               pytest tests (subdirectories mirror the subpackages)
data/                market data (prices.csv, returns.csv)
data/results/        outputs of the validation and experiment scripts
docs/                LaTeX documents
notes/               roadmap and step plans
```
