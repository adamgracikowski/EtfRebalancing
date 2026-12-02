# Krok 03. Pobranie danych

Status: w trakcie. Branch `feature/market-data` z `origin/main` (merge PR #3: `5d548fa`).

## Context

Kroki 04 (silnik) i 05 (Monte Carlo) potrzebują prawdziwych miesięcznych stóp zwrotu 3 klas aktywów w PLN. Dziś `load_returns` czyta `data/returns.csv`, którego nie ma, więc aplikacja i testy działają na `synthetic_returns`. Karta Z1 (rozdział 5) ustala dane: IOO (akcje), AGG (obligacje), GLD (złoto), ceny skorygowane o dywidendy z Yahoo Finance (`yfinance`), kurs USD/PLN z NBP. Krok kończy się plikiem z danymi, który powstaje jednym poleceniem, a jego zakres obejmuje kryzys 2008.

Sprawdzone w planowaniu (lokalnie, liczby robocze): Yahoo ma GLD od listopada 2004 i `PLN=X` od grudnia 2003, a API NBP (tabela A) zwraca kursy z 2004 r. Wspólny zakres stóp to 2004-12 do 2026-11, czyli 264 miesiące, tyle samo co domyślne `synthetic_returns`.

## Decyzje (uzgodnione)

| Temat | Decyzja |
|---|---|
| Kurs USD/PLN | API NBP, tabela A, kurs średni `mid`, zapytania w oknach do 93 dni (limit API) |
| Kurs na koniec miesiąca | ostatni kurs NBP opublikowany w dniu końca miesiąca lub przed nim (`asof`), czyli z ostatniego dnia roboczego |
| Ceny | dzienne zamknięcia z `yf.download(..., auto_adjust=True)`, potem ostatnie notowanie miesiąca (`resample("ME").last()`). Bez interwału `1mo`, bo Yahoo oznacza go początkiem miesiąca i podaje niepełny ostatni miesiąc |
| Przeliczenie | cena w PLN to cena w USD razy kurs, stopa $r_t = \frac{P_t K_t}{P_{t-1} K_{t-1}} - 1$ |
| Układ | podpakiet `src/swd/marketdata/`, jedna odpowiedzialność na plik, `data.py` bez zmian. `marketdata` nie jest re-eksportowany w `swd/__init__.py`, więc aplikacja nie importuje yfinance ani requests |
| Uruchomienie | `uv run swd-download` (wpis `[project.scripts] swd-download = "swd.marketdata.cli:main"`) |
| Zakres | start: pierwszy miesiąc, w którym są wszystkie serie. Koniec: ostatni pełny miesiąc w chwili uruchomienia. Opcje `--start`, `--end` i `--out-dir` (domyślnie `data/`) |
| Pliki w repo | `data/returns.csv` (`date,stocks,bonds,gold`, stopy w PLN) i `data/prices.csv` (`date,stocks,bonds,gold,usdpln`: ceny ETF w USD z końca miesiąca i kurs NBP). Ceny skorygowane z Yahoo zmieniają się po każdej dywidendzie, więc ponowne pobranie nie daje identycznego pliku, a `prices.csv` pozwala sprawdzić przeliczenie i daje stopy w USD do porównania z kalkulatorem w kroku 09 |
| Zależność | `uv add requests` (dotąd tylko zależność yfinance) |

## Struktura

```
src/swd/marketdata/
  __init__.py      # re-eksport: TICKERS, PriceSource, RateSource, YahooPrices, NbpRates,
                   #             MarketData, MarketDataBuilder
  sources.py       # PriceSource, RateSource (Protocol)
  yahoo.py         # YahooPrices
  nbp.py           # NbpRates, date_windows, NBP_MAX_DAYS
  monthly.py       # to_month_end, rate_at_month_end, last_complete_month_end
  dataset.py       # MarketData, PRICES_FILE, RETURNS_FILE
  builder.py       # TICKERS, MarketDataBuilder
  cli.py           # main (argparse)
tests/marketdata/
  conftest.py      # FakePrices, FakeRates
  test_nbp.py, test_monthly.py, test_dataset.py, test_builder.py, test_cli.py, test_data_files.py
```

## Kontrakty

Średni poziom obiektowości jak w kroku 02: źródła danych jako `Protocol` (prawdziwe i fałszywe w testach), wynik jako frozen dataclass.

```python
# sources.py
class PriceSource(Protocol):
    def daily_close(self, tickers: list[str], start: date, end: date) -> DataFrame  # USD, kolumny = tickery
class RateSource(Protocol):
    def daily_rate(self, currency: str, start: date, end: date) -> Series           # PLN za 1 jednostkę

# yahoo.py
class YahooPrices      # PriceSource, yfinance, auto_adjust=True, ValueError przy brakującym tickerze

# nbp.py
NBP_MAX_DAYS = 93
def date_windows(start, end, max_days=NBP_MAX_DAYS) -> list[tuple[date, date]]
class NbpRates         # RateSource, requests, okna z date_windows, raise_for_status, timeout w konstruktorze

# monthly.py
def to_month_end(daily: DataFrame) -> DataFrame                          # ostatnie notowanie miesiąca
def rate_at_month_end(daily: Series, months: DatetimeIndex) -> Series    # asof
def last_complete_month_end(today: date) -> date

# dataset.py
@dataclass(frozen=True)
class MarketData:
    prices: DataFrame                    # indeks końców miesięcy `date`, kolumny ASSETS + "usdpln"
    def returns(self) -> DataFrame       # format load_returns: ASSETS, proste stopy w PLN, bez 1. miesiąca
    def save(self, out_dir: Path) -> tuple[Path, Path]   # prices.csv, returns.csv

# builder.py
TICKERS: dict[str, str] = {"stocks": "IOO", "bonds": "AGG", "gold": "GLD"}
class MarketDataBuilder:
    def __init__(self, prices: PriceSource, rates: RateSource, tickers=TICKERS)
    def build(self, start: date | None, end: date | None) -> MarketData

# cli.py
def main(argv: list[str] | None = None) -> None   # YahooPrices + NbpRates, wypisuje zakres i liczbę miesięcy
```

`build` pobiera dzienne serie, zamienia je na końce miesięcy i przycina do miesięcy z kompletem danych. Luka w środku zakresu (brak miesiąca lub NaN) daje `ValueError`, podobnie brak tickera w odpowiedzi Yahoo. Doc comments opisują formaty i uproszczenie kursu: kurs NBP jest ustalany ok. 12:00 czasu polskiego, a zamknięcie notowań w USA jest wieczorem.

## Testy

Bez sieci, CI bez zmian. Fałszywe źródła w `tests/marketdata/conftest.py` (`FakePrices`, `FakeRates`, deterministyczne dane dzienne):

- `test_nbp.py`: `date_windows` pokrywa zakres bez przerw i nakładania, żadne okno nie przekracza 93 dni. `NbpRates` z podmienionym `requests.get` skleja okna w jedną serię,
- `test_monthly.py`: koniec miesiąca w weekend daje ostatni dzień notowań, kurs przez `asof`, `last_complete_month_end` (2026-12-02 daje 2026-11-30, 2026-11-30 daje 2026-11-30),
- `test_dataset.py`: cena +10% i kurs -5% daje stopę $1{,}1 \cdot 0{,}95 - 1 = 0{,}045$, `save` zapisuje oba pliki, `load_returns` czyta `returns.csv`,
- `test_builder.py`: przycięcie startu do najpóźniej startującej serii, `ValueError` przy luce w środku zakresu,
- `test_cli.py`: `main` z fałszywymi źródłami (monkeypatch klas w `swd.marketdata.cli`) zapisuje oba pliki w `tmp_path`,
- `test_data_files.py`: `load_returns()` na `data/returns.csv` daje ciągłe końce miesięcy bez NaN, zakres obejmuje 2008-01 do 2009-12, `prices.csv` zgadza się z `returns.csv`.

## Podkroki i commity

Każdy podkrok kończy się `ruff check`, `ruff format --check` i `pytest` (przez `rtk uv run`), pokazaniem zmian i approve.

| Commit | Ścieżki | Poza commitem |
|---|---|---|
| `add market data plan` | `notes/implementation/03-market-data.md`, `notes/implementation-roadmap.md` (krok 02 `merged` `5d548fa`, krok 03 `in progress`, zakres kroku 03) | `CLAUDE.md`, `.claude/` |
| `add market data download` | `src/swd/marketdata/`, `pyproject.toml`, `uv.lock`, `tests/marketdata/` (bez `test_data_files.py`) | jw. |
| `add market data files` | `data/returns.csv`, `data/prices.csv`, `data/.gitkeep` (usunięty), `tests/marketdata/test_data_files.py`, `README.md` (sekcja o danych, `marketdata/` w Layout), plan (wykonanie, liczby robocze) | jw. |
| `mark market data in review` (po push i PR) | roadmapa (`in review`, PR), plan (lista commitów), `notes/dependency-graph.md` (S03 `done`) | jw. |

## Weryfikacja

- testy i ruff lokalnie, CI zielone na PR,
- `uv run swd-download`: powstają oba pliki, 264 wiersze stóp od 2004-12 do 2026-11,
- skrypt kontrolny (liczby robocze): roczna średnia i zmienność każdej klasy, najgorszy miesiąc, stopy za 2008 r. w USD i w PLN, porównanie kursu z końca kilku miesięcy z tabelą NBP, brak skoków powyżej 30% w miesiącu,
- `uv run streamlit run app.py`: ostrzeżenie o danych syntetycznych znika,
- `uv build`: `swd/marketdata/` w paczce, `swd-download` w entry points.
