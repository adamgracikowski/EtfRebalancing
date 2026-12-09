# Krok 09. Walidacja silnika i scenariusze historyczne

Status: zmergowany (PR #10, merge `6c19a95`). Commity: `cd8d9a3 add engine validation plan`, `f0c3a3f add engine reference checks`, `27dab59 add crisis scenarios`, `108d3c3 add calculator comparison`. Branch `experiment/engine-validation` z `origin/main` (merge PR #8: `c844f38`). Review na tym etapie pominięte na życzenie.

## Context

Krok 04 (silnik `PortfolioSimulator`, reguły A0-A3) i krok 05 (`MonteCarlo`, `Evaluator`) są zmergowane. Silnik ma testy jednostkowe, ale nikt nie porównał go z niezależnym narzędziem ani nie sprawdził na pełnych przebiegach. Roadmapa wymaga dwóch rzeczy. Pierwsza to porównanie wyniku bez podatku i prowizji z ogólnodostępnym kalkulatorem. Druga to przebiegi A0-A3 startujące przed kryzysem 2008, pandemią 2020 i spadkami 2022. Wyniki (tabele, wykresy, opis zgodności) trafią do raportu (krok 11) i są warunkiem kalibracji (krok 10). Znalezione błędy silnika zgłaszamy MK.

## Decyzje (uzgodnione)

| Temat | Decyzja |
|---|---|
| Kalkulator | testfol.io. Liczy w USD, więc porównanie idzie na stopach w USD z `data/prices.csv`. Przeliczenie na PLN sprawdzono w kroku 03 |
| Konfiguracje kalkulatora | 5 przebiegów portfela IOO/AGG/GLD 60/30/10: A0 i A1 bez dopłat, A0 i A1 z dopłatą 1000/mies., A2 z pasmem bezwzględnym 5 p.p. bez dopłat (jeśli testfol.io ma pasma bezwzględne, inaczej A2 pominięte z adnotacją). A3 nie ma odpowiednika w kalkulatorze, sprawdza go implementacja wzorcowa |
| Poziomy porównania | dodatkowo 3 przebiegi 100% IOO, AGG i GLD. (1) dane: nasze stopy USD vs stopy z testfol.io, (2) silnik: `PortfolioSimulator` na stopach z testfol.io vs portfel testfol.io, (3) całość: `PortfolioSimulator` na naszych stopach USD vs portfel testfol.io |
| Ustawienia kalkulatora | kapitał 100 000, okres 2004-12-31 do 2026-11-30 (zakup na zamknięciu 31.12.2004 = nasz pierwszy miesiąc 2005-01), bez kosztów. U nas `Params(commission_rate=0, commission_min=0, min_trade=0, tax_rate=0)` |
| Dodatkowe sprawdzenia | (a) niezależna implementacja wzorcowa A0-A3 bez kosztów (własna logika reguł, bez `swd.rules`) porównana z `PortfolioSimulator` na całej historii PLN, (b) niezmienniki na 500 ścieżkach MC $\times$ 4 reguły przy domyślnych `Params`, (c) test średniej ceny zakupu: dwa zakupy po różnych cenach i częściowa sprzedaż (uwaga L4 z review PR #8) |
| Scenariusze | stałe daty startu: 2007-10 (kryzys 2008), 2020-01 (pandemia), 2021-12 (spadki 2022). Każdy przebieg trwa 60 miesięcy: 2007-10 do 2012-09, 2020-01 do 2024-12 i 2021-12 do 2026-11. Domyślne `Params` (100 000 PLN, 1000 PLN/mies., 60/30/10, prowizja 0,29% min. 5 PLN, podatek 19%, $\delta$ = 5 p.p.) |
| Wykres scenariusza | dwa panele: wartość netto A0-A3 w PLN z linią sumy wpłat oraz obsunięcie wartości jednostki (podstawa K2) w czasie. Teksty po polsku, bez tytułu (opis daje podpis rysunku w raporcie), szerokość 15 cm (szerokość tekstu), czcionka Latin Modern Roman 9 pt jak w dokumentach LaTeX (`lmodern`), plik OTF w `src/swd/validation/fonts/` z licencją GUST |
| Kod | podpakiet `src/swd/validation/`, jedna odpowiedzialność na plik, polecenie `uv run swd-validate` |
| Wyniki | `data/results/validation/` (katalog `data/results/` z roadmapy, krok 10 doda obok swój podkatalog). matplotlib jako nowa zależność (`uv add matplotlib`), API `Figure` bez `pyplot` (bez zależności od backendu na CI). Wykresy w PNG i PDF |
| Surowe eksporty | `data/validation/testfolio/` w repozytorium, żeby porównanie było odtwarzalne: `history.csv` (dzienne wartości 8 przebiegów), `events.json` (daty rebalansingu i dopłat), `requests.json` (parametry zapytań) |
| Dopłaty w kalkulatorze | darmowy plan testfol.io dzieli dopłaty tylko według bieżących wag ("Current weights"), nasze A0 i A1 według wag docelowych. Na poziomie silnika reguła jest owinięta w `CurrentWeightContributions` (tylko do walidacji), na poziomie całości porównywane są reguły aplikacji, a różnicę opisuje reguła rozdziału dopłat |
| Próg zgodności (roboczy) | na poziomie silnika (te same stopy) różnica wartości końcowej poniżej 0,5% albo wyjaśniona. Na poziomie danych i całości: różnice opisane i przypisane przyczynom, bez sztywnego progu |
| Błędy silnika | sprawdzenie, które wykryje błąd: stop, opis dla MK. Sposób poprawki (PR MK albo commit tutaj) ustalam z Tobą wtedy |

## Struktura

Stan po implementacji (pierwotny plan nazywał część elementów inaczej, zmiany opisuje sekcja Wykonanie):

```
src/swd/validation/
  __init__.py      # re-eksport publicznych nazw (nie re-eksportowany w swd/__init__.py)
  reference.py     # ReferenceSimulator (bez kosztów, własna logika A0-A3), zero_cost, reference_gaps
  invariants.py    # INVARIANTS, money_balance, check_history(history, params, returns), InvariantAudit(params, simulator).run(paths)
  scenarios.py     # Scenario (frozen: key, start, months), SCENARIOS, ScenarioResult (frozen), ScenarioRunner, scenario_summary
  testfolio.py     # TestfolioExport (frozen: history, events; load, month_end, asset_returns, rebalancing_dates, cashflow_dates)
  calculator.py    # usd_returns, CurrentWeightContributions, CalculatorRun (frozen), CALCULATOR_RUNS, rebalancing_dates,
                   # CalculatorComparer(export, returns).compare() -> CalculatorComparison (frozen, tabele 3 poziomów)
  plots.py         # report_style, scenario_figure, calculator_figure, save_figure (matplotlib, Latin Modern, teksty przez t())
  fonts/           # lmroman10-regular.otf, GUST-FONT-LICENSE.TXT
  cli.py           # main(argv): --data-dir, --out-dir, --testfolio-dir, --paths
tests/validation/
  test_reference.py, test_invariants.py, test_scenarios.py, test_plots.py,
  test_testfolio.py, test_calculator.py, test_validation_cli.py
data/validation/testfolio/
  history.csv, events.json, requests.json
data/results/validation/
  reference.csv            # maks. różnica wzorzec vs silnik per reguła
  invariants.csv           # liczba ścieżek z naruszeniem per niezmiennik i reguła
  scenarios/summary.csv    # scenariusz x reguła: K1-K4, CAGR, Sharpe, podatek, prowizje, suma wpłat
  scenarios/<key>.png|pdf
  calculator/data.csv, engine.csv, end_to_end.csv, differences.png|pdf
```

Test średniej ceny zakupu jest w `tests/test_simulate.py`, bo sprawdza tylko `PortfolioSimulator`.

Do wykorzystania: `PortfolioSimulator` (`src/swd/simulate.py`), `Evaluator.evaluate`, `unit_value`, `max_drawdown` (`src/swd/metrics.py`), `MonteCarlo(...).paths` (`src/swd/montecarlo.py`), `make_rule` (`src/swd/rules.py`), `load_returns` (`src/swd/data.py`), `MarketData.load` (`src/swd/marketdata/dataset.py`, stopy USD z kolumn `ASSETS`), `t` i nazwy reguł `rule.<code>.name` (`src/swd/i18n.py`, `locales/*.toml`). Nowe teksty w sekcji `[validation]` w `pl.toml` i `en.toml` (test zgodności kluczy).

Niezmienniki (każda ścieżka i każdy miesiąc, tolerancja $10^{-9}$): `cash` $\ge 0$, `value` $\ge 0$, `net_value` $\le$ `value`, wagi sumują się do 1, gdy coś jest zainwestowane, `trades`, `tax`, `commission` $\ge 0$, A0 i A3 bez podatku (brak sprzedaży), K2 w $[0, 1]$. Bilans pieniędzy (`cash_balance`, tolerancja $10^{-6}$ PLN): $\sum_j w_{t,j} \frac{V_t - G_t}{1 + r_{t,j}} + G_t = V_{t-1} + c_t - P_t - T_t$, gdzie $V$ to wartość, $G$ gotówka, $c_t$ dopłata, $P_t$ prowizje, $T_t$ podatek, $V_{-1} = 0$.

## Podkroki i commity

Każdy podkrok kończy się `rtk uv run ruff check`, `ruff format --check` i `pytest`, pokazaniem zmian i wyników oraz approve. Poza commitami: `CLAUDE.md`, `.claude/`, `notes/pr7-review.md`, `notes/pr8-review.md`.

| # | Commit | Ścieżki |
|---|---|---|
| 0 | `add engine validation plan` | `notes/implementation/09-engine-validation.md`, `notes/implementation-roadmap.md` (krok 04 `merged`, #8, `c844f38`, krok 09 `in progress`, zakres kroku 09), `notes/dependency-graph.md` (S04 `done`), `notes/implementation/04-simulation-engine.md` (status po merge'u) |
| 1 | `add engine reference checks` | `src/swd/validation/__init__.py`, `reference.py`, `invariants.py`, `tests/validation/test_reference.py`, `test_invariants.py`, `test_average_cost.py` |
| 2 | `add crisis scenarios` | `src/swd/validation/scenarios.py`, `plots.py`, `cli.py`, `pyproject.toml` (matplotlib, `swd-validate`), `uv.lock`, `src/swd/locales/pl.toml`, `en.toml`, testy, `README.md` (sekcja walidacji, Layout), `data/results/validation/` (reference, invariants, scenarios), plan (wykonanie, liczby robocze) |
| 3 | `add calculator comparison` | `src/swd/validation/testfolio.py`, `calculator.py`, `plots.py`, `cli.py`, testy (fałszywy eksport w `tmp_path`), `data/validation/testfolio/*.csv`, `data/results/validation/calculator/`, plan (opis zgodności i wyjaśnienie różnic) |
| 4 | `fix review findings` (na żądanie) | wg uwag |
| 5 | `mark engine validation in review` (po push i PR) | roadmapa (`in review`, PR), plan (lista commitów), graf (S09 `done`) |

Podkrok 3 wymaga Twojej pracy w testfol.io. Na początku podkroku 2 podam dokładne ustawienia 8 przebiegów, żebyś zrobił je równolegle. Na start sprawdzisz w aplikacji: pasma bezwzględne, moment dopłat i rebalansingu rocznego, eksport CSV.

Spodziewane źródła różnic do opisania: ceny testfol.io vs skorygowane zamknięcia Yahoo (dywidendy), moment dopłaty (u nas początek miesiąca), termin rebalansingu rocznego (u nas zamknięcie 31.12) i częstotliwość sprawdzania pasma (u nas raz w miesiącu, testfol.io możliwie dziennie), sposób rozdziału dopłat bez rebalansingu.

## Weryfikacja

- testy i ruff lokalnie, CI zielone na PR,
- `uv run swd-validate` odtwarza wszystkie pliki w `data/results/validation/` (powtarzalnie: seed 42),
- implementacja wzorcowa zgodna z `PortfolioSimulator` bez kosztów (różnica rzędu błędu numerycznego), zero naruszeń niezmienników,
- tabele 3 poziomów porównania z testfol.io i wyjaśnienie różnic w sekcji Wykonanie planu,
- wykresy scenariuszy obejrzane (PNG), liczby robocze w planie oznaczone jako robocze.

## Wykonanie

### Podkrok 1. Implementacja wzorcowa, niezmienniki, średnia cena zakupu

- `ReferenceSimulator` śledzi liczbę jednostek i indeks cen (silnik śledzi wartości i koszt nabycia), regułę rozpoznaje tylko po kodzie. `reference_gaps` przyjmuje fabrykę symulatora, domyślnie `PortfolioSimulator`, dodatkowo `zero_cost(params)`,
- `check_history` sprawdza 7 niezmienników (`INVARIANTS`), `InvariantAudit` zlicza ścieżki z naruszeniem per reguła,
- test średniej ceny: zakupy akcji po cenie 1 i 1,5, częściowa sprzedaż w styczniu. Podatek 356,25 PLN (FIFO dałoby 380 PLN), wartość netto po podatku przy likwidacji 144 300 PLN. Silnik liczy zgodnie ze średnią ceną zakupu, błędów nie znaleziono.

### Podkrok 2. Scenariusze i `swd-validate`

- odstępstwa od planu: opcja `--paths` (liczba ścieżek audytu, w testach 2), test CLI w `tests/validation/test_validation_cli.py`, bo `test_cli.py` jest już w `tests/marketdata/` (pytest bez `__init__.py` nie rozróżnia plików o tej samej nazwie),
- po uwagach do wykresów: bez tytułów, szerokość 15 cm, czcionka Latin Modern Roman 9 pt z pliku `lmroman10-regular.otf` (kopia z dystrybucji TeX z licencją GUST, dołączona do pakietu, więc wykresy wyglądają tak samo bez LaTeX-a i na CI), PDF bez daty utworzenia, więc ponowne uruchomienie daje identyczne pliki,
- `uv run swd-validate` trwa ok. 14 s (lokalnie), zapisuje `reference.csv`, `invariants.csv`, `scenarios/summary.csv` i wykresy PNG oraz PDF.

Liczby robocze (wyjście `swd-validate`, dane `data/returns.csv`):

- implementacja wzorcowa a `PortfolioSimulator` bez kosztów na 264 miesiącach w PLN: największa różnica względna wartości od $6{,}4 \cdot 10^{-16}$ (A0) do $1{,}4 \cdot 10^{-15}$ (A1), ta sama liczba transakcji we wszystkich regułach,
- niezmienniki: 0 naruszeń na 500 ścieżkach po 180 miesięcy $\times$ 4 reguły przy domyślnych `Params`,
- scenariusze (domyślne `Params`, wpłaty 159 000 PLN w każdym):

| Scenariusz | Wariant | K1 [PLN] | K2 | K3 | K4 | CAGR | Podatek [PLN] | Prowizje [PLN] |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2008 (2007-10 do 2012-09) | A0 | 204 102 | 0,2743 | 0,0974 | 20,4 | 0,0622 | 0 | 784 |
| | A1 | 202 089 | 0,2761 | 0,0274 | 20,8 | 0,0597 | 1 176 | 892 |
| | A2 | 202 839 | 0,2749 | 0,0233 | 21,2 | 0,0607 | 1 537 | 926 |
| | A3 | 202 534 | 0,2755 | 0,0397 | 12,4 | 0,0603 | 0 | 584 |
| 2020 (2020-01 do 2024-12) | A0 | 240 481 | 0,1025 | 0,0624 | 20,4 | 0,1042 | 0 | 784 |
| | A1 | 235 194 | 0,1008 | 0,0256 | 21,0 | 0,0984 | 1 215 | 878 |
| | A2 | 237 262 | 0,1015 | 0,0269 | 20,8 | 0,1007 | 1 435 | 923 |
| | A3 | 234 976 | 0,1008 | 0,0160 | 12,4 | 0,0982 | 0 | 584 |
| 2022 (2021-12 do 2026-11) | A0 | 229 836 | 0,1013 | 0,0580 | 20,4 | 0,0925 | 0 | 784 |
| | A1 | 226 268 | 0,1008 | 0,0235 | 21,0 | 0,0885 | 1 053 | 875 |
| | A2 | 226 101 | 0,1013 | 0,0262 | 20,6 | 0,0883 | 665 | 851 |
| | A3 | 225 298 | 0,1014 | 0,0142 | 12,4 | 0,0874 | 0 | 584 |

Obserwacje (robocze):

- w PLN najgłębszy spadek 2008 przypada na lipiec 2008 (obsunięcie jednostki ok. 27,5%), przed upadkiem Lehman Brothers. Od jesieni 2008 słabnący złoty podnosi wartość aktywów w USD, co zgadza się z obserwacją kursową z kroku 03,
- K2 różni się między regułami najwyżej o 0,3 p.p. w każdym scenariuszu. Spadki zaczynają się w pierwszych miesiącach, zanim wagi zdążą odpłynąć od docelowych, więc rebalansing nie ma czego ograniczać,
- A0 ma najwyższe K1 we wszystkich trzech scenariuszach, ale też najwyższe K3 (średni dryf 5,8-9,7 p.p.). A1 i A2 płacą 665-1 537 PLN podatku w 5 lat,
- A3 ma najmniej transakcji (12,4 na rok) i zerowy podatek, a K3 najniższe w scenariuszach 2020 i 2022,
- K4 liczy wszystkie transakcje, także zakupy z dopłat: A0, który nigdy nie rebalansuje, ma 20,4 transakcji na rok (przy domyślnym `min_trade` akcje kupowane co miesiąc, obligacje co 2 miesiące, złoto co 5). A1 i A2 dokładają do tego tylko 0,2-0,8 transakcji na rok. A3 ma 12,4, bo każda dopłata trafia do jednej klasy (59 dopłat i 3 zakupy początkowe w 5 lat).

### Podkrok 3. Porównanie z testfol.io

- przebiegi pobrane 2026-12-07 przez izolowaną przeglądarkę (Playwright, pusty profil): formularz kalkulatora wysyła zapytanie `POST /api/backtest`, więc 8 przebiegów poszło trzema takimi zapytaniami (limit 5 portfeli na zapytanie, dopłata wspólna dla zapytania), bez konta,
- ustalenia o kalkulatorze (z odpowiedzi API, plan darmowy):
  - dopłata miesięczna wpływa na zamknięciu ostatniej sesji miesiąca, od 2005-01-31 do 2026-10-30, czyli 262 razy, tyle co u nas (u nas na początku następnego miesiąca). Wartość kalkulatora na koniec miesiąca zawiera więc o jedną dopłatę więcej, porównanie ją odejmuje,
  - rebalansing roczny na zamknięciu ostatniej sesji roku (np. 2005-12-30), co odpowiada naszemu styczniowi,
  - pasmo bezwzględne 5 p.p. sprawdzane codziennie (19 rebalansingów, np. 2008-10-07, 2020-03-23), u nas raz w miesiącu,
  - dopłaty dzielone według bieżących wag, inne sposoby (np. "Toward target weights") tylko w planie Pro,
- odstępstwa od planu: jeden plik `history.csv` zamiast 8 plików, dodatkowy wiersz `a2_daily` (nasz A2 na dziennych stopach kalkulatora), jeden wykres `calculator/differences` (różnica względna wartości na koniec miesiąca, poziom całości) zamiast wykresu na konfigurację, klasa `CalculatorComparer` buduje wynik `CalculatorComparison`,
- `swd-validate` pomija porównanie, gdy brak eksportu lub `prices.csv`.

Liczby robocze (wyjście `swd-validate`, okres 2005-01 do 2026-11, 263 miesiące, start 100 000 USD):

| Poziom | Przebieg | Różnica wartości końcowej | Największa różnica w miesiącu | Rebalansingi nasze / kalkulatora |
|---|---|---:|---:|---|
| silnik | A0 | $-9{,}0 \cdot 10^{-9}$ | $8{,}0 \cdot 10^{-8}$ | 0 / 0 |
| silnik | A1 | $-1{,}2 \cdot 10^{-8}$ | $8{,}0 \cdot 10^{-8}$ | 21 / 21, te same miesiące |
| silnik | A2 (stopy miesięczne) | $-1{,}46\%$ | $2{,}54\%$ | 13 / 19 |
| silnik | A2 (stopy dzienne) | $-1{,}7 \cdot 10^{-8}$ | $8{,}4 \cdot 10^{-8}$ | 19 / 19, te same dni |
| silnik | A0, dopłaty wg bieżących wag | $-1{,}7 \cdot 10^{-9}$ | $7{,}1 \cdot 10^{-8}$ | 0 / 0 |
| silnik | A1, dopłaty wg bieżących wag | $-4{,}1 \cdot 10^{-9}$ | $7{,}1 \cdot 10^{-8}$ | 21 / 21, te same miesiące |
| całość | A0 | $-0{,}018\%$ | $0{,}040\%$ | 0 / 0 |
| całość | A1 | $0{,}043\%$ | $0{,}056\%$ | 21 / 21 |
| całość | A2 | $-1{,}44\%$ | $2{,}52\%$ | 13 / 19 |
| całość | A0, dopłaty | $1{,}13\%$ | $2{,}02\%$ | 0 / 0 |
| całość | A1, dopłaty | $0{,}027\%$ | $0{,}096\%$ | 21 / 21 |

Dane (nasze stopy USD z `prices.csv` a stopy przebiegów jednoaktywowych): średnioroczna stopa akcji 9,344% wobec 9,347%, obligacji 2,951% wobec 2,940%, złota 9,685% w obu, korelacja miesięcznych stóp od 0,99978 (obligacje) do 0,999999. Największa różnica stopy miesięcznej: akcje 0,071 p.p. (2009-06), obligacje 0,248 p.p. (2018-11), złoto 0,024 p.p. (2005-02).

Opis zgodności (roboczy):

- silnik liczy tak samo jak kalkulator: na tych samych stopach A0, A1 i obie wersje z dopłatami różnią się o mniej niż $10^{-7}$ wartości (zaokrąglenie wartości kalkulatora do centów), z tymi samymi miesiącami rebalansingu. A2 na dziennych stopach daje tę samą wartość i te same 19 dni rebalansingu, więc reguła progowa jest zgodna, a różnica 1,46% na stopach miesięcznych wynika tylko z częstotliwości sprawdzania pasma (raz w miesiącu dostrzega 13 przekroczeń zamiast 19),
- różnice danych są małe: do 0,011 p.p. w średniorocznej stopie (obligacje). Trzy największe różnice akcji wypadają w czerwcu, złoto (bez dywidend) różni się najmniej, więc prawdopodobną przyczyną jest odmienne ujęcie dywidend w cenach skorygowanych Yahoo i w danych kalkulatora. Na poziomie całości A0 i A1 różnią się przez to najwyżej o 0,06% w miesiącu,
- A0 z dopłatami różni się na poziomie całości o 1,13% (maks. 2,02%), bo aplikacja dzieli dopłatę według wag docelowych, a kalkulator według bieżących. Po owinięciu reguły w `CurrentWeightContributions` różnica znika (poziom silnika), więc wynika z reguły rozdziału dopłat, a nie z błędu. W A1 coroczny rebalansing przywraca wagi docelowe, więc ta różnica zostaje mała (0,027%),
- błędów silnika nie znaleziono, zgłoszenie do MK niepotrzebne.

## Poprawki po review

| Uwaga | Poprawka |
|---|---|
| M1. Niezmienniki nie wykrywały pieniędzy powstających lub znikających między miesiącami (błąd w ścieżce kosztów i podatku przeszedłby audyt) | nowy niezmiennik `cash_balance` z funkcji `money_balance`, `check_history` przyjmuje stopy ścieżki. Test: 500 PLN dopisane od miesiąca 13 łamie tylko `cash_balance`, bilans w miesiącu 13 wynosi dokładnie 500 PLN. Audyt na 500 ścieżkach: 0 naruszeń także dla nowego niezmiennika |
| L1. Konflikt w notatkach z otwartym PR #9 (`feature/integration`) | bez zmian w tym PR: konflikt rozwiązuje PR mergowany jako drugi, zachowując obie zmiany (S08 i S09 przekreślone, `class S00,S01,S02,S03,S04,S05,S06,S07,S08,S09 done`, oba wiersze tabel) |
| L2. Test średniej ceny w testach walidacji | przeniesiony do `tests/test_simulate.py` |
| L3. `_number` w `plots.py` dublował `format_number` | `plots.py` używa `swd.ui.formatting.format_number`, wykresy po polsku bez zmian |
| L4. Test zepsutego miesiąca bez przypadków `value_non_negative` i `drawdown_in_unit_interval` | przypadek z ujemną wartością sprawdza oba niezmienniki |
| L5. Struktura w planie z nazwami, których nie ma w kodzie | sekcja Struktura opisuje dostarczony kod |
| Q1. K4 A0 (20,4) to głównie zakupy z dopłat | dopisana obserwacja w podkroku 2 |
