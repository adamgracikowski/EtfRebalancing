# Krok 03. Pobranie danych

Status: w review (PR #5). Commity: `a159b2c add market data plan`, `0de39e8 add market data download`, `8b7daa0 add market data files`, `168d0f1 fix review findings`, `dec0958 merge main`. Branch `feature/market-data` z `origin/main` (merge PR #3: `5d548fa`).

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

## Wykonanie

- Zależność `requests>=2.34.2` dodana przez `uv add requests`. Pobranie `uv run swd-download` (2026-12-02) dało 264 stopy od 2004-12 do 2026-11 (265 miesięcy cen od 2004-11), czas ok. 11 s.
- Odstępstwa od planu:
  - `last_complete_month_end` w ostatnim dniu miesiąca zwraca koniec poprzedniego miesiąca (2026-11-30 daje 2026-10-31), bo zamknięcia notowań z tego dnia może jeszcze nie być. Bieżący miesiąc nigdy nie jest pełny,
  - `NbpRates` przyjmuje w konstruktorze sesję HTTP (`session`), test podaje fałszywą sesję zamiast podmieniać `requests.get`,
  - kontrola wieku kursu: kurs NBP starszy niż 10 dni przed końcem miesiąca (`MAX_RATE_AGE_DAYS`) daje `ValueError`,
  - dodatki: `MarketData.load(directory)`, walidacja formatu w `MarketData.__post_init__` (kolumny, kolejne końce miesięcy, brak NaN), stała `RATE_COLUMN`, test `test_yahoo.py` z podmienionym `yf.download`,
  - bez `--start` ceny są pobierane od `HISTORY_START` (2000-01-01), a kursy NBP dopiero od 10 dni przed pierwszym miesiącem z kompletem cen (mniej zapytań do NBP).
- Liczby robocze (skrypt kontrolny w scratchpadzie, dane z 2026-12-02, stopy w PLN, 264 miesiące):

| Klasa | Średnia roczna | Zmienność roczna | CAGR PLN | CAGR USD | Najgorszy miesiąc | Maks. obsunięcie PLN |
|---|---|---|---|---|---|---|
| akcje (IOO) | 0,1102 | 0,1237 | 0,1076 | 0,0948 | -0,1068 (2008-06) | -0,3645 |
| obligacje (AGG) | 0,0493 | 0,1310 | 0,0418 | 0,0298 | -0,0870 (2010-07) | -0,3129 |
| złoto (GLD) | 0,1188 | 0,1814 | 0,1078 | 0,0950 | -0,1408 (2010-07) | -0,3997 |

- stopy roczne w PLN (w USD): 2008 akcje -0,2228 (-0,3610), obligacje 0,3124 (0,0790), złoto 0,2762 (0,0492), kurs USD/PLN +0,2163. 2022: akcje -0,0930 (-0,1634), obligacje -0,0570 (-0,1302), złoto 0,0758 (-0,0077), kurs +0,0842,
- brak miesięcy ze stopą powyżej 30% co do modułu, stopy przeliczone z `prices.csv` zgadzają się z `returns.csv`,
- kurs NBP a Yahoo `PLN=X` na końcach miesięcy: mediana różnicy względnej 0,0026, maksimum 0,0184 (2005-08),
- obserwacja: w PLN obligacje AGG mają zmienność roczną (0,1310) wyższą niż akcje IOO (0,1237). W USD zmienność wynosi: akcje 0,1533, obligacje 0,0449, złoto 0,1739, a kurs USD/PLN ma 0,1341. Korelacja miesięcznych zmian kursu z miesięcznymi stopami w USD: akcje -0,6353, obligacje -0,2351, złoto -0,3329. Zmienność obligacji w PLN pochodzi więc głównie z kursu, a ujemna korelacja kursu z akcjami (złoty słabnie, gdy akcje spadają) obniża zmienność akcji w PLN. To skutek uproszczenia z karty Z1 (obligacje amerykańskie zamiast polskich, bez zabezpieczenia walutowego), do omówienia w ograniczeniach raportu.
- Poprawki po review (PR #5):
  - L1: `MarketDataBuilder.build` przycina jawne `end` do ostatniego pełnego miesiąca, więc `--end` w bieżącym miesiącu nie zapisuje niepełnego miesiąca jako pełnego. Bieżąca data przychodzi z parametru konstruktora `today` (domyślnie `date.today`), test na fałszywych źródłach,
  - L2: konflikt w roadmapie z PR #4 rozwiązany przez merge `origin/main` do brancha, zachowane wiersze kroków 03 i 06,
  - L3: commit `mark market data in review` (roadmapa, plan, graf zależności),
  - L4: README podaje osobno początek `prices.csv` (listopad 2004) i `returns.csv` (grudzień 2004),
  - Q1: efekt walutowy (obserwacja w liczbach roboczych) do omówienia z zespołem przed krokami 04 i 10, bez zmian w kodzie i danych.
