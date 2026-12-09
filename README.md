<p align="center">
  <img src="docs/readme/app-ranking.png" alt="Ranking of rebalancing rules in the application" width="100%">
</p>

<h1 align="center">EtfRebalancing</h1>

<p align="center">
  <b>Decision support system for choosing a rebalancing rule for an ETF portfolio,<br>
  based on tax-aware Monte Carlo simulation and AHP</b>
</p>

<p align="center">
  <a href="https://github.com/adamgracikowski/EtfRebalancing/actions/workflows/ci.yml"><img src="https://github.com/adamgracikowski/EtfRebalancing/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <img src="https://img.shields.io/badge/python-3.13-3776AB?logo=python&logoColor=white" alt="Python 3.13">
  <a href="https://docs.astral.sh/uv/"><img src="https://img.shields.io/badge/uv-managed-DE5FE9?logo=uv&logoColor=white" alt="uv"></a>
  <img src="https://img.shields.io/badge/Streamlit-app-FF4B4B?logo=streamlit&logoColor=white" alt="Streamlit">
  <img src="https://img.shields.io/badge/NumPy-013243?logo=numpy&logoColor=white" alt="NumPy">
  <img src="https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white" alt="pandas">
  <a href="https://github.com/astral-sh/ruff"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json" alt="Ruff"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#results">Results</a> ·
  <a href="docs/project-report/project-report.pdf">Report (PDF, Polish)</a> ·
  <a href="#authors">Authors</a>
</p>

## About

An individual investor builds a portfolio of three ETFs over 10-20 years: global stocks (IOO), bonds (AGG) and gold (GLD), with target weights such as 60/30/10, an initial capital and a fixed monthly contribution, all in PLN. Prices move at different speeds, so the weights drift away from the target, usually towards stocks. Restoring them (rebalancing) limits risk, but it is not free: every sale at a profit on a regular brokerage account costs 19% capital gains tax, and every trade costs a broker commission. On an IKE (Polish individual retirement account) the tax is 0%.

The system does not guess which rule is best. It **simulates the consequences** of four rebalancing rules month by month on 500 Monte Carlo scenarios, measures them with four criteria and **ranks them according to the investor's own preferences** expressed with the Analytic Hierarchy Process (AHP). The investor sees the cost of each rule in PLN, the spread of outcomes instead of a single path, and a ranking tailored to their priorities.

> [!NOTE]
> The application is a decision support prototype built as a university project. It shows the consequences of rules under the model's assumptions and is not investment advice.

## Highlights

- **Tax- and cost-aware engine**: monthly simulation with contributions, commissions of 0.29% (min. 5 PLN), capital gains tax on the average purchase price and the tax due on liquidating the portfolio at the end of the horizon.
- **Monte Carlo scenarios**: 500 paths of 180 months built with a 12-month moving block bootstrap from 264 months of history (Dec 2004 - Nov 2026). All rules are evaluated on the same paths.
- **AHP preferences**: three ready-made investor profiles or 6 pairwise comparisons on the Saaty scale, with the consistency ratio (CR) check and a hint which comparison to revise.
- **Transparent ranking**: weighted sum of min-max normalised criteria, with the contribution of each criterion to the score and a flag for rules that exceed the investor's drawdown limit.
- **Validated**: an independent reference implementation, balance invariants on every path and month, and a comparison with the [testfol.io](https://testfol.io) backtesting calculator.
- **Bilingual UI**: Polish and English.

## How it works

```mermaid
flowchart LR
    Y["Yahoo Finance<br/>IOO, AGG, GLD"] --> R["Monthly returns in PLN<br/>264 months"]
    N["NBP<br/>USD/PLN rate"] --> R
    R --> MC["Monte Carlo<br/>500 paths x 180 months<br/>12-month block bootstrap"]
    P["Portfolio parameters<br/>capital, contribution,<br/>weights, account, costs"] --> S
    MC --> S["Simulation of A0-A3<br/>tax, commissions, cash"]
    S --> K["Criteria K1-K4<br/>per path"]
    I["Investor preferences<br/>profile or pairwise comparisons"] --> W["AHP weights<br/>and CR check"]
    K --> RK["Weighted-sum ranking<br/>and drawdown limit flag"]
    W --> RK
    RK --> APP["Streamlit application"]
```

### Alternatives: rebalancing rules

| Code | Rule | How it works |
|---|---|---|
| A0 | No rebalancing (buy and hold) | Buys the starting portfolio, splits contributions by the target weights, never sells |
| A1 | Calendar, once a year | Every January sells the overweight assets and buys the underweight ones back to the target weights |
| A2 | Threshold | Checks the weights every month and rebalances when any weight drifts by more than $\delta$ (default 5 pp) |
| A3 | Cash-flow | Never sells, the whole contribution goes to the most underweight asset |

The account type (regular with 19% tax or IKE with 0%) is a parameter under which the same four rules are compared.

### Criteria

| Code | Criterion | Direction | Measure | In the ranking |
|---|---|---|---|---|
| K1 | Final net value | max | Portfolio value at the end of the horizon after commissions, taxes and liquidation tax, in PLN | median over paths |
| K2 | Drawdown risk | min | Maximum drawdown of the portfolio unit value, in % | median over paths |
| K3 | Risk profile consistency | min | Mean weight drift: the largest deviation of a weight from its target, averaged over months, in pp | mean over paths |
| K4 | Effort | min | Number of trades per year | mean over paths |

K2 is measured on the unit value of the portfolio, like for an investment fund, so monthly contributions do not hide market declines.

### Preferences and ranking

The investor compares the criteria in pairs (e.g. *is the final value more important than the drawdown risk, and how many times?*). The answers form a reciprocal $4 \times 4$ matrix $A$, and the criterion weights $w$ are its principal eigenvector normalised to sum to 1. Consistency is measured with

```math
\mathrm{CI} = \frac{\lambda_{\max} - n}{n - 1}, \qquad \mathrm{CR} = \frac{\mathrm{CI}}{\mathrm{RI}_n}, \qquad n = 4,\ \mathrm{RI}_4 = 0.90,
```

and comparisons with $\mathrm{CR} \ge 0.10$ are rejected. Each criterion is min-max normalised across the four rules (1 for the best rule, 0 for the worst), and the score of rule $i$ is $s_i = \sum_k w_k z_{ik}$.

| Profile | K1 | K2 | K3 | K4 | CR |
|---|---:|---:|---:|---:|---:|
| Cautious | 0.160 | 0.467 | 0.277 | 0.095 | 0.012 |
| Balanced | 0.351 | 0.351 | 0.189 | 0.109 | 0.004 |
| Growth-oriented | 0.599 | 0.189 | 0.106 | 0.106 | 0.010 |

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/readme/app-preferences.png" alt="Preferences tab"></td>
    <td width="50%"><img src="docs/readme/app-results.png" alt="Results tab"></td>
  </tr>
  <tr>
    <td align="center"><b>Preferences</b>: investor profile or own pairwise comparisons, AHP weights, CR and the drawdown limit</td>
    <td align="center"><b>Results</b>: net value of A0-A3 (median and 10-90 percentile band) and criteria K1-K4</td>
  </tr>
</table>

## Results

All numbers come from the [project report](docs/project-report/project-report.pdf) (in Polish), which is generated from the outputs of the prototype and of the `swd-validate` and `swd-calibrate` tools.

### Example decision

An investor starts with 100,000 PLN, contributes 1,000 PLN a month for 15 years (279,000 PLN in total), holds 60% stocks, 30% bonds and 10% gold on a regular account, pays 0.29% commission (min. 5 PLN), sets a 25% drawdown limit and chooses the balanced profile:

| Rule | K1 median [k PLN] (P10-P90) | K2 [%] | K3 [pp] | K4 [trades/year] | Tax [PLN] | Commissions [PLN] | Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| A0 | 681 (483-1,004) | 20.9 | 9.8 | 20.4 | 0 | 1,804 | 0.357 |
| A1 | 637 (468-916) | 20.8 | 2.4 | 20.9 | 14,833 | 2,560 | 0.333 |
| A2 | 638 (467-917) | 20.7 | 2.5 | 20.8 | 15,586 | 2,648 | 0.442 |
| A3 | 658 (474-949) | 20.5 | 4.3 | 12.1 | 0 | 1,184 | **0.764** |

The system recommends **A3 (cash-flow rebalancing)**. It is not the best in every criterion, but it is never the worst: it has the lowest median drawdown and the fewest trades, and only A0 ends with a higher value. A0 drifts on average 9.8 pp away from the target weights, so the portfolio becomes riskier than intended. A1 and A2 hold the weights best, but pay about 15 thousand PLN of tax and end 43-44 thousand PLN below A0.

The spread between scenarios is much larger than the differences between rules: the final value of A3 ranges from 474 to 949 thousand PLN, while the medians of the rules differ by at most 44 thousand PLN. The choice of a rule does not decide whether the investment succeeds, only how much of it the investor keeps.

<details>
<summary><b>What-if: other accounts and profiles</b></summary>

| Account | Profile | A0 | A1 | A2 | A3 |
|---|---|---:|---:|---:|---:|
| regular | cautious | 0.166 | 0.469 | 0.607 | **0.842** |
| regular | balanced | 0.357 | 0.333 | 0.442 | **0.764** |
| regular | growth-oriented | 0.605 | 0.183 | 0.251 | **0.655** |
| IKE | cautious | 0.166 | 0.664 | 0.748 | **0.748** |
| IKE | balanced | 0.357 | 0.479 | 0.552 | **0.668** |
| IKE | growth-oriented | **0.605** | 0.262 | 0.318 | 0.558 |

On IKE the median K1 grows by 89-95 thousand PLN, because neither sales nor the liquidation of the portfolio are taxed. For the growth-oriented profile A0 and A3 should be treated as equivalent: across five Monte Carlo seeds A0 wins in four on the regular account and in all five on IKE.

</details>

### Engine validation

| Method | Result |
|---|---|
| Independent reference implementation of A0-A3 without costs (264 months in PLN) | max. relative difference 1.4e-15, identical number of trades |
| Invariants on 500 paths x 180 months x 4 rules (non-negative cash, net value not above gross value, money balance to 1e-6 PLN, ...) | no violations |
| [testfol.io](https://testfol.io) on the calculator's own returns, A0 and A1 with and without contributions | difference below 1e-7, rebalancing in the same months |
| testfol.io, A2 checked on daily returns | difference -1.7e-8 |

The only larger difference (-1.46% for A2 on monthly returns) comes from how often the weights are checked: the calculator checks the threshold daily, the prototype monthly.

### Historical crises

<p align="center">
  <img src="docs/readme/crisis-2008.png" alt="Rules A0-A3 from October 2007 to September 2012" width="85%">
</p>

Rules A0-A3 over 60 months from October 2007 (top: net value against total contributions, bottom: drawdown of the unit value). In the 2008, 2020 and 2022 scenarios the drawdown K2 differs between the rules by at most 0.3 pp, because the declines started before the weights had time to drift. A0 ends with the highest value in each period, but also with the largest weight drift (5.8-9.7 pp), and A3 pays no tax and trades the least.

### Calibration of the A2 threshold

<p align="center">
  <img src="docs/readme/delta-calibration.png" alt="Criteria of rule A2 depending on the threshold delta" width="85%">
</p>

Averages over five seeds of 500 paths, regular account. A threshold of **3 pp** is too tight for monthly data: it rebalances more than once a year, pays the most tax and loses to A1 in all 30 cases (five seeds, three profiles, two account types). **10 pp** is too wide: it rebalances once every six years and drifts more than A3, which never sells. **5 pp** keeps the drift close to A1 (2.51 vs 2.39 pp) with about 41% fewer rebalancings, so it remains the default.

### Sensitivity to tax and commissions

<p align="center">
  <img src="docs/readme/costs-tax-sensitivity.png" alt="Ranking score of A0-A3 for three profiles, regular and IKE account, with and without commission" width="85%">
</p>

Removing commissions does not change the winner on the regular account in any of the 15 cases (five seeds, three profiles). The cost of rebalancing comes mainly from tax: annual rebalancing (A1) lowers the median K1 against A0 by 38,217 PLN, of which 15,039 PLN is tax paid before the end of the horizon, while extra commissions are only 772 PLN on average. Perturbing each AHP weight by ±10% changed the winner in 1 of 120 cases on the regular account and in 5 of 120 on IKE.

<details>
<summary><b>Limitations</b></summary>

- Tax is computed from the average purchase price, while Polish law uses FIFO, and losses are not carried over between years.
- The history covers 22 years and Monte Carlo only rearranges its fragments, so it cannot generate a crisis deeper than those that already happened.
- IOO approximates global stocks, bonds are US bonds, and the exchange rate is a single series of NBP average rates without a currency spread.
- A2 checks the threshold once a month, so it misses short breaches that a daily check would catch.
- Min-max normalisation amplifies small differences, especially in K2, where the rules differ by less than 1 pp.
- K4 also counts purchases from contributions, so it mainly separates A3 from the other rules.
- 500 paths are not enough to separate A1 and A2, whose final values differ by less than 1%.
- Cash waiting to be invested earns no interest, and the model ignores IKE contribution limits.

</details>

## Quick start

### Prerequisites

- [Git](https://git-scm.com/)
- [uv](https://docs.astral.sh/uv/), which downloads the Python version from `.python-version` (3.13) and installs the locked dependencies by itself:

  ```bash
  # macOS and Linux
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```

  ```powershell
  # Windows
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```

### Install and run

```bash
git clone https://github.com/adamgracikowski/EtfRebalancing.git
cd EtfRebalancing
uv sync                          # create .venv with Python 3.13 and all dependencies
uv run streamlit run app.py      # open http://localhost:8501
```

The market data is committed in `data/`, so the application works offline. It opens in Polish: switch the language at the top of the sidebar or open http://localhost:8501/?lang=en.

### Using the application

- **Sidebar**: simulation parameters (capital, contribution, horizon, target weights, account type, A2 threshold, transaction costs). They take effect after **Recompute**, everything in the main area applies at once.
- **Preferences**: a ready-made investor profile or 6 pairwise comparisons on the Saaty scale and the optional drawdown limit, with the AHP weights and the consistency ratio. For CR of 0.10 or more the app names the comparison to revise.
- **Results**: net value of A0-A3 (median and 10-90 percentile band), criteria K1-K4 and their distribution across Monte Carlo paths.
- **Ranking**: weighted-sum ranking, contribution of each criterion to the score and the drawdown limit flag.

Every **Recompute** with new parameters simulates the four rules on 500 Monte Carlo paths, one rule per worker process: about 4-5 s, plus about a second for starting the workers after the server starts. Parameters computed before are read from the cache at once. The widget theme is set in `.streamlit/config.toml`, the chart colors in `src/swd/ui/theme.py`. After changing code in `src/swd/`, restart the server: Streamlit reloads `app.py` only.

## Command-line tools

| Command | What it does | Output |
|---|---|---|
| `uv run swd-download` | Downloads month-end prices of IOO, AGG and GLD (Yahoo Finance) and the NBP USD/PLN rate up to the last complete month | `data/prices.csv`, `data/returns.csv` |
| `uv run swd-validate` | Reference implementation, invariants, crisis scenarios and the testfol.io comparison (a dozen or so seconds) | `data/results/validation/` |
| `uv run swd-calibrate` | A2 threshold calibration and ranking sensitivity across five Monte Carlo seeds (a few minutes) | `data/results/calibration/` |

<details>
<summary><b>Market data</b> (<code>swd-download</code>, options: <code>--start</code>, <code>--end</code>, <code>--out-dir</code>)</summary>

- `prices.csv` (from November 2004): prices adjusted for dividends (USD) of IOO (stocks), AGG (bonds) and GLD (gold) from Yahoo Finance, and the NBP average USD/PLN rate (`usdpln`),
- `returns.csv` (from December 2004, the first month of prices has no return): simple monthly returns in PLN (`date,stocks,bonds,gold`), the input of the simulation.

Yahoo Finance recomputes adjusted prices after every dividend, so a new download differs slightly from the committed files.

</details>

<details>
<summary><b>Engine validation</b> (<code>swd-validate</code>, options: <code>--data-dir</code>, <code>--out-dir</code>, <code>--testfolio-dir</code>, <code>--paths</code>)</summary>

- `reference.csv`: differences between the simulator without costs and an independent reference implementation of rules A0-A3,
- `invariants.csv`: number of Monte Carlo paths (500, seed 42, default parameters) on which a simulated history breaks an invariant, e.g. negative cash or net value above value,
- `scenarios/summary.csv` and one figure per scenario (PNG and PDF): rules A0-A3 over 60 months from 2007-10 (2008 crisis), 2020-01 (pandemic) and 2021-12 (2022 declines) with the default parameters,
- `calculator/`: comparison without costs, in USD, with backtests of the [testfol.io](https://testfol.io) calculator stored in `data/validation/testfolio/`: fund returns (`data.csv`), the simulator on the calculator's own returns (`engine.csv`), the application's rules on `data/prices.csv` (`end_to_end.csv`) and the relative difference of month-end values (`differences`).

</details>

<details>
<summary><b>Calibration and sensitivity</b> (<code>swd-calibrate</code>, options: <code>--data-dir</code>, <code>--out-dir</code>, <code>--paths</code>, <code>--seeds</code>, <code>--workers</code>)</summary>

Every analysis is repeated for five independent 500-path Monte Carlo seeds (`42, 7, 123, 2026, 9999`). The command writes per-seed CSV tables, cross-seed count tables (`robustness_*.csv`) and figures averaged across seeds (PNG and PDF):

- `delta_*`, `robustness_delta_*` and `delta_calibration`: threshold calibration of A2 (3, 5 and 10 pp on a 2-15 pp grid) against A0, A1 and A3 on regular and IKE accounts,
- `costs_tax_*`, `robustness_costs_tax_winners.csv` and `costs_tax_sensitivity`: 2 x 2 sensitivity to capital gains tax (19% vs 0% IKE) and commissions (0.29% min. 5 PLN vs 0%) across the three investor profiles,
- `ahp_weights.csv`, `robustness_ahp_changes.csv` and `ahp_sensitivity`: one-at-a-time ±10% perturbations of the AHP criterion weights,
- `seeds.csv`: regular-account criteria and rankings across the five seeds,
- `k4_definitions.csv`, `robustness_k4_winners.csv` and `k4_sensitivity`: K4 counting all trades compared with rebalancing-only trades and active allocation decisions.

</details>

### Python API

To evaluate the rules outside the application, e.g. in experiment scripts, use `swd.run_variants`:

```python
from swd import Params, load_returns, process_pool, run_variants

if __name__ == "__main__":  # worker processes import this script again
    returns = load_returns()
    with process_pool() as pool:
        results = run_variants(returns, Params(delta=0.03), executor=pool)
    print(results["A2"].criteria())
```

## Development

```bash
uv run pytest               # tests
uv run ruff check           # lint
uv run ruff format          # format (use --check to only verify)
```

CI runs the same checks on every push to `main` and on pull requests. Add dependencies with `uv add <package>` (or `uv add --dev <package>` for tools) and commit `pyproject.toml` together with `uv.lock`.

## Project layout

```
app.py               Streamlit application
src/swd/             package: model, data, rules, simulation, Monte Carlo, metrics, AHP,
                     pipeline (rules evaluated on Monte Carlo paths, in parallel)
src/swd/ui/          display layer of the app: labels, number formatting, tables, charts
src/swd/marketdata/  market data download (swd-download)
src/swd/validation/  engine validation and historical scenarios (swd-validate)
src/swd/calibration/ threshold calibration and ranking sensitivity (swd-calibrate)
src/swd/locales/     Polish and English texts of the app and the figures
tests/               pytest tests (subdirectories mirror the subpackages)
data/                market data (prices.csv, returns.csv) and the testfol.io export
data/results/        outputs of the validation and experiment scripts
docs/                LaTeX documents (problem card, report, presentation) and README images
notes/               roadmap and step plans (in Polish)
```

## Documentation

- [Project report](docs/project-report/project-report.pdf) (Polish): methods, architecture, verification, an example decision and deployment.
- [Decision problem card](docs/project-overview/project-overview.pdf) (Polish): decision maker, alternatives, criteria and data.

## Authors

<table align="center">
  <tr>
    <td align="center" width="33%">
      <a href="https://github.com/adamgracikowski">
        <img src="https://images.weserv.nl/?url=avatars.githubusercontent.com/u/138117618&w=120&h=120&fit=cover&mask=circle" width="120" alt="Adam Grącikowski"><br>
        <b>Adam Grącikowski</b>
      </a><br>
      <sub>Repository structure and class contracts, market data, engine validation and crisis scenarios, project report</sub>
    </td>
    <td align="center" width="33%">
      <a href="https://github.com/mikolajkarbowski">
        <img src="https://images.weserv.nl/?url=avatars.githubusercontent.com/u/67231265&w=120&h=120&fit=cover&mask=circle" width="120" alt="Mikołaj Karbowski"><br>
        <b>Mikołaj Karbowski</b>
      </a><br>
      <sub>Simulation engine of A0-A3 with tax and commissions, threshold calibration and sensitivity analysis, presentation</sub>
    </td>
    <td align="center" width="33%">
      <a href="https://github.com/Saikarr">
        <img src="https://images.weserv.nl/?url=avatars.githubusercontent.com/u/160714213&w=120&h=120&fit=cover&mask=circle" width="120" alt="Marcin Falkowski"><br>
        <b>Marcin Falkowski</b>
      </a><br>
      <sub>Monte Carlo and criteria K1-K4, AHP and ranking, Streamlit application and integration, problem card</sub>
    </td>
  </tr>
</table>

<p align="center">
  Project for the <i>Decision Support Systems</i> course at Warsaw University of Technology,<br>
  supervised by dr inż. Grzegorz Kunikowski.
</p>
