# Krok 02. Repozytorium i interfejsy

Status: w review (PR #3). Commity: `c8d517f add repo interfaces plan`, `aa148ec add python project`, `225a7fb add interface contracts and stubs`, `c6f955b add i18n and stub app`, `c7d5b75 add ci pipeline`. Branch `feature/repo-interfaces` z `origin/main` (merge PR #2: `5ebfc0a`).

## Context

W `main` jest tylko szkielet (pusty `src/`, `data/`, dokumenty LaTeX). Kroki 04-07 mają ruszyć równolegle, więc potrzebny jest wspólny fundament: projekt Pythona zarządzany przez `uv`, pakiet `swd` z obiektowymi kontraktami i zaślepkami w ustalonym formacie danych, test dymny, zaślepkowa aplikacja Streamlit i CI. Kontrakty z tego kroku obowiązują wszystkie moduły (zasada przekrojowa roadmapy), zespół zatwierdza je na spotkaniu i w PR.

## Decyzje (uzgodnione)

| Temat | Decyzja |
|---|---|
| Układ | `src/swd/` (układ src), `tests/`, `app.py` w korzeniu, pakiet instalowany edytowalnie przez `uv sync` |
| Zależności | `pyproject.toml` + `uv.lock` (commitowany), backend `uv_build`, `module-name = "swd"`, projekt `etf-rebalancing` |
| Python | `.python-version` = 3.13, `requires-python = ">=3.12"` |
| Narzędzia | ruff (lint + format) i pytest w grupie `dev`, bez mypy |
| CI | `.github/workflows/ci.yml`: push na `main` i PR, Ubuntu, `uv sync --locked`, `ruff check`, `ruff format --check`, `pytest` |
| Nazwy | angielskie identyfikatory i kolumny (`stocks, bonds, gold`, `value, net_value`), kody A0-A3 i K1-K4 bez zmian |
| Styl kontraktów | średni poziom obiektowości: komponenty jako klasy z konfiguracją w konstruktorze i jedną metodą główną, wyniki jako frozen dataclass, szeregi czasowe w `DataFrame` |
| Symulator | `Simulator` (`Protocol`), zaślepka `StubSimulator`, prawdziwa implementacja w kroku 04 jako osobna klasa |
| Pozostałe komponenty | konkretne klasy (`MonteCarlo`, `Evaluator`, `Ahp`, `Ranker`) z ciałami-zaślepkami zastępowanymi w miejscu w krokach 05-06 |
| Reguły | wzorzec Strategia: `RebalancingRule` (`Protocol`), klasy `BuyAndHold`, `Calendar`, `Threshold`, `CashFlow`, kod wariantu jako `Rule(StrEnum)` |
| `Params` | frozen dataclass z wartościami domyślnymi i walidacją w `__post_init__` |
| Jednostki | ułamki dziesiętne (stopa 0.012, waga 0.6, K2 0.25, K3 0.046, podatek 0.19), procenty tylko w UI |
| Dane zaślepek | `synthetic_returns(months, seed)`, używane przez testy i przez aplikację, gdy brak `data/returns.csv` |
| i18n | pliki `src/swd/locales/pl.toml` i `en.toml`, funkcja `t(key, lang)`, domyślnie PL, przełącznik w panelu bocznym i parametr URL `?lang=en` |
| Zakres i18n | mechanizm i klucze bazowe (A0-A3, K1-K4, klasy aktywów, profile, etykiety zaślepkowej aplikacji), krok 07 dopisuje kolejne |
| Agregacja | percentyle po ścieżkach i pasmo wartości w kontrakcie (`VariantResult`), limit MDD w `Ranker` |

## Wartości domyślne `Params`

Z karty Z1 i roadmapy: `initial_capital=100_000`, `target_weights=(0.6, 0.3, 0.1)`, `horizon_years=15` (180 miesięcy jak w `MonteCarlo`), `commission_rate=0.0029`, `commission_min=5.0`, `min_trade=500.0`, `tax_rate=0.19` (IKE: 0.0), `delta=0.05`, `mdd_limit=0.25`. Uzgodnione: `monthly_contribution=1_000`. `risk_free_rate=0.0` z komentarzem, że wartość z NBP ustala krok 05.

## Struktura projektu

```
.github/workflows/ci.yml
.python-version
pyproject.toml, uv.lock
README.md                  # instrukcja uruchomienia (po angielsku)
app.py                     # zaślepkowa aplikacja Streamlit
data/                      # returns.csv z kroku 03
src/swd/
  __init__.py              # publiczne API (re-eksport)
  model.py                 # ASSETS, CRITERIA, Rule, Params
  results.py               # History, Metrics, VariantResult
  data.py                  # load_returns, synthetic_returns
  rules.py                 # RebalancingRule, BuyAndHold, Calendar, Threshold, CashFlow, make_rule
  simulate.py              # Simulator (Protocol), StubSimulator
  montecarlo.py            # MonteCarlo
  metrics.py               # Evaluator
  ahp.py                   # Ahp, Ranker, PROFILES
  i18n.py                  # t, LANGUAGES, DEFAULT_LANGUAGE
  locales/pl.toml, en.toml
tests/
  test_model.py, test_interfaces.py, test_i18n.py, test_app.py
```

`src/.gitkeep` usunięty. `.gitignore` dostaje `.venv/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`.

## Kontrakty

```python
# model.py
ASSETS = ("stocks", "bonds", "gold")
CRITERIA = {"K1": "max", "K2": "min", "K3": "min", "K4": "min"}
class Rule(StrEnum): A0, A1, A2, A3
@dataclass(frozen=True)
class Params: ...                      # pola z sekcji Wartości domyślne

# results.py
@dataclass(frozen=True)
class History:
    rule: Rule
    frame: DataFrame                   # format poniżej
@dataclass(frozen=True)
class Metrics:
    k1: float; k2: float; k3: float; k4: float
    cagr: float; sharpe: float; tax: float; commission: float
    def criteria(self) -> dict[str, float]          # {"K1": ..., "K4": ...}
@dataclass(frozen=True)
class VariantResult:
    rule: Rule
    histories: list[History]
    metrics: list[Metrics]
    def summary(self) -> DataFrame                   # wiersz na wskaźnik, kolumny p10, p50, p90, mean
    def criteria(self) -> Series                     # K1-K4 do rankingu: mediana K1, K2, średnia K3, K4
    def value_bands(self, column="net_value") -> DataFrame   # indeks dat, kolumny p10, p50, p90

# data.py
load_returns(path="data/returns.csv") -> DataFrame
synthetic_returns(months=264, seed=42) -> DataFrame

# rules.py
class RebalancingRule(Protocol):
    code: Rule
    def target_trades(self, date, values: ndarray, target_weights: ndarray,
                      cash: float) -> ndarray              # PLN na klasę, + kupno, - sprzedaż
class BuyAndHold, Calendar, Threshold(delta), CashFlow     # A0, A1, A2, A3
make_rule(code: Rule | str, params: Params) -> RebalancingRule

# simulate.py
class Simulator(Protocol):
    def run(self, returns: DataFrame, rule: RebalancingRule) -> History
class StubSimulator:
    def __init__(self, params: Params)

# montecarlo.py
class MonteCarlo:
    def __init__(self, n=500, block=12, months=180, seed=42)
    def paths(self, returns: DataFrame) -> list[DataFrame]

# metrics.py
class Evaluator:
    def __init__(self, params: Params)
    def evaluate(self, history: History) -> Metrics

# ahp.py
PROFILES: dict[str, ndarray]                  # cautious, balanced, growth
class Ahp:
    def __init__(self, matrix: ndarray)       # 4 x 4, kolejność K1-K4
    weights: ndarray; cr: float
    is_consistent: bool                       # cr < 0.10
    @classmethod
    def from_profile(cls, name: str) -> Ahp
class Ranker:
    def __init__(self, weights: ndarray, mdd_limit: float | None = None)
    def rank(self, results: DataFrame) -> DataFrame

# i18n.py
t(key: str, lang: str = "pl") -> str
```

Formaty danych:

- **Stopy zwrotu** (`load_returns`, `synthetic_returns`, `MonteCarlo.paths`): indeks `DatetimeIndex` końców miesięcy o nazwie `date`, kolumny `ASSETS`, proste miesięczne stopy w PLN. CSV z kroku 03: `date,stocks,bonds,gold`. Ścieżki Monte Carlo mają daty od miesiąca po ostatnim miesiącu historii (A1 potrzebuje stycznia).
- **`History.frame`**: wiersz na miesiąc, ten sam indeks co `returns`, kolumny `value` (ETF i gotówka), `net_value` (po podatku przy likwidacji), `cash` (niezainwestowana gotówka), `w_stocks`, `w_bonds`, `w_gold` (wagi samych ETF, bez gotówki), `trades` (liczba wykonanych zakupów i sprzedaży w miesiącu, łącznie z zakupem startowym i zakupami z dopłat), `tax`, `commission` (PLN w miesiącu). Symulacja obejmuje wszystkie wiersze `returns`.
- **`Metrics`**: `k1` (PLN), `k2`, `k3` (ułamki), `k4` (transakcje na rok), `cagr`, `sharpe`, `tax`, `commission` (sumy w PLN).
- **Reguła**: `target_trades` dostaje dostępną gotówkę (trzymaną z poprzednich miesięcy plus dopłatę) i zwraca zamierzone kwoty transakcji o sumie równej tej gotówce. Prowizje, podatek, kwotę minimalną i stan portfela (jednostki, koszt nabycia, gotówka) obsługuje symulator, wspólnie dla wszystkich reguł. Transakcje poniżej `min_trade` nie są wykonywane, ich kwota czeka jako nieoprocentowana gotówka (karta Z1, ograniczenia).
- **`Ranker.rank`**: `results` z indeksem A0-A3 i kolumnami K1-K4 z `VariantResult.criteria()` (mediana K1 i K2, średnia K3 i K4 według karty Z1, stała `RANKING_STATISTICS`), wynik: kolumny `score` (0-1), `rank` (1 = najlepszy), `mdd_breach` (bool), posortowany po `rank`.

Zaślepki (zastępowane w krokach 04-06, do tego czasu deterministyczne i w poprawnym formacie):

- reguły: `BuyAndHold` dzieli dopłatę według wag docelowych, `Calendar`, `Threshold` i `CashFlow` przywracają wagi co miesiąc, żeby wykres i ranking różniły się między wariantami (krok 04),
- `StubSimulator`: wykonuje wszystkie transakcje reguł bez kosztów i kwoty minimalnej, `cash = 0`, `net_value = value`, `tax = commission = 0` (krok 04 dodaje prawdziwy symulator jako osobną klasę),
- `MonteCarlo.paths`: losowanie miesięcy ze zwracaniem z `numpy.random.default_rng(seed)` (bootstrap blokowy to krok 05),
- `Evaluator.evaluate`: `k1` z ostatniej `net_value`, `k4` z sumy `trades`, reszta prostymi wzorami lub stałymi (krok 05),
- `VariantResult.summary`, `value_bands`: percentyle pandas (krok 05 może je zostawić),
- `Ahp`: równe wagi 0.25, CR 0.0, `PROFILES`: macierze jedynek (krok 06),
- `Ranker.rank`: równe wyniki, flaga `K2 > mdd_limit` (krok 06),
- `synthetic_returns`: rozkład normalny ze stałym ziarnem, parametry ilustracyjne opisane w doc comment jako nieestymowane z danych.

Każda klasa i funkcja ma doc comment z formatem wejścia i wyjścia, zaślepki dodatkowo zdanie, że są zaślepką.

## i18n

`t(key, lang)` czyta plik TOML z `importlib.resources` (cache `functools.cache`), spłaszcza tabele do kluczy z kropkami (`rule.A1.name`), brak klucza daje `KeyError`. Klucze bazowe: `app.*`, `asset.<name>`, `rule.<A0..A3>.name/description`, `criterion.<K1..K4>.name/unit`, `metric.<cagr|sharpe|tax|commission>`, `profile.<name>`, `param.<field>`, `result.<score|rank|mdd_breach>`.

## Aplikacja `app.py` (zaślepkowa)

Wybór języka (selectbox w panelu bocznym, startowo z `st.query_params["lang"]`), kilka pól `Params`, dane z `load_returns` albo `synthetic_returns` z ostrzeżeniem, `MonteCarlo` + `StubSimulator` + `Evaluator` dla A0-A3 w `st.cache_data`, wykres mediany `net_value`, tabela K1-K4 (`p50`) i ranking z `Ahp.from_profile` i `Ranker`. Pełna aplikacja to krok 07, podmiana `StubSimulator` na prawdziwy symulator to krok 08.

## Testy

- `test_model.py`: walidacja `Params` (wagi różne od 1, ujemne wartości), `Rule("A1")`, `make_rule` dla każdego kodu,
- `test_interfaces.py`: test dymny całego przepływu na `synthetic_returns`: kolumny i indeksy `History.frame`, `StubSimulator` spełnia `Simulator`, każda reguła spełnia `RebalancingRule`, powtarzalność `MonteCarlo` przy tym samym ziarnie, wagi `Ahp` sumują się do 1, `Ranker.rank` ma indeks A0-A3, `VariantResult.summary` ma kolumny `p10, p50, p90`,
- `test_i18n.py`: `pl.toml` i `en.toml` mają te same klucze, każdy `Rule`, kryterium i klasa aktywów ma nazwę, nieznany klucz daje `KeyError`,
- `test_app.py`: `streamlit.testing.v1.AppTest` uruchamia `app.py` w obu językach bez wyjątku.

## Podkroki i commity

Każdy podkrok kończy się `ruff check`, `ruff format --check` i `pytest` (przez `uv run`), pokazaniem zmian i approve.

| Commit | Ścieżki | Poza commitem |
|---|---|---|
| `add repo interfaces plan` | `notes/implementation/02-repo-interfaces.md`, `notes/implementation-roadmap.md` (krok 01 `merged`, krok 02 `in progress`, ścieżki `src/swd/`, angielskie nazwy i klasy w krokach 02-08) | `CLAUDE.md`, `.claude/` |
| `add python project` | `pyproject.toml`, `uv.lock`, `.python-version`, `.gitignore`, `src/.gitkeep` (usunięty), `src/swd/__init__.py`, `src/swd/model.py`, `tests/test_model.py`, `README.md` | jw., `.venv/` |
| `add interface contracts and stubs` | `src/swd/{results,data,rules,simulate,montecarlo,metrics,ahp}.py`, `src/swd/__init__.py`, `tests/test_model.py`, `tests/test_interfaces.py` | jw. |
| `add i18n and stub app` | `src/swd/i18n.py`, `src/swd/locales/`, `app.py`, `tests/test_i18n.py`, `tests/test_app.py`, `README.md` | jw. |
| `add ci pipeline` | `.github/workflows/ci.yml` | jw. |
| `mark repo interfaces in review` (po push i PR) | roadmapa (`in review`, PR), plan (lista commitów), `notes/dependency-graph.md` (S02 `done`) | jw. |

Zależności dodawane przez `uv add numpy pandas streamlit yfinance` i `uv add --dev pytest ruff` (dolne granice wpisuje uv). Wersja `astral-sh/setup-uv` i `actions/checkout`: najnowsza główna, sprawdzona przy implementacji.

## Weryfikacja

- `uv sync` na czystym klonie, `uv run pytest` przechodzi, `uv run ruff check` i `ruff format --check` bez uwag,
- `uv run streamlit run app.py`: aplikacja startuje, przełącznik PL/EN zmienia teksty, `?lang=en` otwiera wersję angielską, wykres i ranking A0-A3 widoczne (sprawdzenie ręczne),
- `uv build`: pliki `locales/*.toml` są w paczce,
- CI zielone na PR.

## Do zrobienia przez zespół

Spotkanie (ok. 1 h): zatwierdzenie struktury i kontraktów z sekcji Kontrakty. Uwagi zespołu wchodzą do PR przed mergem.

## Wykonanie

- Wersje z `uv.lock` w chwili dodania: numpy 2.5.5, pandas 3.1.2, streamlit 1.68.0, yfinance 1.8.0, pytest 9.2.0, ruff 0.17.6. CI: `actions/checkout@v7`, `astral-sh/setup-uv` v10.4.1 przypięty po SHA (tak zaleca jego README, tag główny `v10` nie istnieje).
- Odstępstwa od planu:
  - `RebalancingRule.target_trades` przyjmuje i zwraca tablice `numpy` w kolejności `ASSETS` zamiast `Series`. Reguła jest wołana co miesiąc na każdej ścieżce (500 ścieżek razy 4 reguły razy 180 miesięcy, czyli 360000 wywołań), a operacje na `Series` są o rząd wielkości wolniejsze.
  - kontrakt `Simulator.run` ustala kolejność zdarzeń w miesiącu: dopłata (w pierwszym miesiącu kapitał początkowy) i transakcje na początku miesiąca, potem stopy zwrotu, wiersz `t` to stan na koniec miesiąca `t`. Suma transakcji reguły równa się dopłacie (portfel nie trzyma gotówki).
  - dodatki do kontraktów: `Params.months` i `Params.weights`, `History.years`, `Metrics.as_series()`, stałe `HISTORY_COLUMNS`, `PERCENTILES`, `CR_THRESHOLD`, `DEFAULT_RETURNS_PATH`, w `i18n` funkcja `messages(lang)` i wstawianie wartości `t(key, lang, **values)`.
  - zaślepka `Evaluator` liczy K2 (maksymalne obsunięcie `value`) i K3 (średni dryf wag) prostymi wzorami, CAGR i Sharpe to 0. Krok 05 sprawdza je lub zastępuje, m.in. wpływ dopłat na obsunięcie.
  - zaślepka `Ranker` daje każdemu wariantowi wynik 0.5, miejsca według kolejności wejścia.
  - aplikacja: horyzont 10-20 lat (zakres z karty), próg A2 1-20 p.p., limit MDD 5-60%.
- `uv build`: paczka zawiera `swd/locales/pl.toml` i `en.toml`.
- Liczby robocze (Windows, lokalnie): przebieg zaślepek dla 500 ścieżek, 4 reguł i 180 miesięcy trwa ok. 5,8 s (ścieżki 0,04 s). 42 testy trwają ok. 16 s, głównie `test_app.py` (dwa pełne przebiegi aplikacji).
- Poprawki po review (raport w PR #3):
  - M1: gotówka w kontrakcie. Kolumna `cash` w `History.frame`, `value` obejmuje gotówkę, argument reguły `contribution` zmieniony na `cash` (gotówka trzymana plus dopłata), w `Simulator.run` opisane pomijanie transakcji poniżej `min_trade`. Uzgodnione: wagi liczone względem samych ETF, bez gotówki.
  - M2: `VariantResult.summary()` ma kolumnę `mean`, nowa metoda `VariantResult.criteria()` i stała `RANKING_STATISTICS` (mediana K1 i K2, średnia K3 i K4), z nich korzystają `Ranker.rank` i aplikacja.
  - L1: sygnatura reguły w planie zgodna z kodem (`ndarray`).
  - L3: aplikacja zapisuje wyniki w cache osobno dla każdej reguły, a `mdd_limit` i `delta` (poza A2) nie wchodzą do klucza. Liczby robocze (lokalnie): pierwsze uruchomienie ok. 8,5 s, zmiana limitu MDD ok. 0,7 s, zmiana progu delta ok. 2,5 s (tylko A2).
  - Q1: uzgodnione, że K4 liczy wszystkie wykonane transakcje, łącznie z zakupem startowym i zakupami z dopłat. Opisane w `History`.
