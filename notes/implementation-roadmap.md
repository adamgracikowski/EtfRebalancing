# Roadmapa implementacji

Roadmapa dzieli projekt SWD "Wybór strategii rebalansingu portfela ETF dla inwestora indywidualnego" na kroki rzędu jednego zadania z podziału pracy zespołu. Każdy krok jest planowany osobno przed rozpoczęciem (plan mode, pytania o decyzje, plan w `notes/implementation/NN-<slug>.md`), zgodnie z workflow z `CLAUDE.md`. Kroki mogą być realizowane poza kolejnością, numeracja się nie zmienia. Zależności między krokami: `notes/dependency-graph.md`.

Treść merytoryczna (warianty A0-A3, kryteria K1-K4, dane, metody) pochodzi z karty problemu decyzyjnego (Zadanie 1, `docs/project-overview/`).

## Zespół

| Skrót | Osoba | Dokumentacja | Implementacja |
|---|---|---|---|
| AG | Adam Grącikowski (Osoba 1) | raport Z2 (krok 11) | repozytorium i interfejsy, pobranie danych, walidacja silnika i scenariusze historyczne |
| MK | Mikołaj Karbowski (Osoba 2) | prezentacja Z3 (krok 12) | silnik symulacji A0-A3 z podatkiem i prowizjami, kalibracja i analiza wrażliwości |
| MF | Marcin Falkowski (Osoba 3) | karta Z1 (krok 01) | Monte Carlo i wskaźniki K1-K4, moduł AHP, aplikacja Streamlit, integracja |

Kartę Z1, raport Z2 i prezentację robi w całości jedna osoba, implementacją dzielą się wszyscy. Krok można zacząć, gdy wszystkie kroki z kolumny "Zależy od" są zmergowane. Łączny szacunek: AG ok. 10-14 h, MK ok. 9-13 h, MF ok. 9-14 h (bez kroku 00).

## Status

| Krok | Nazwa | Osoba | Branch | Status | PR | Merge | Plan |
|---|---|---|---|---|---|---|---|
| 00 | Szkielet repozytorium | AG | `feature/project-skeleton` | `merged` | #1 | `a704d2f` | `00-project-skeleton.md` |
| 01 | Karta problemu Z1 | MF | `docs/problem-card` | `merged` | #2 | `5ebfc0a` | `01-problem-card.md` |
| 02 | Repozytorium i interfejsy | AG | `feature/repo-interfaces` | `merged` | #3 | `5d548fa` | `02-repo-interfaces.md` |
| 03 | Pobranie danych | AG | `feature/market-data` | `merged` | #5 | `66ce5aa` | `03-market-data.md` |
| 04 | Silnik symulacji A0-A3 | MK | `feature/simulation-engine` | `merged` | #8 | `c844f38` | `04-simulation-engine.md` |
| 05 | Monte Carlo i wskaźniki K1-K4 | MF | `feature/monte-carlo-metrics` | `merged` | #6 | `ee7000f` | `05-monte-carlo-metrics.md` |
| 06 | AHP i ranking | MF | `feature/ahp-ranking` | `merged` | #4 | `3b7b857` | `06-ahp-ranking.md` |
| 07 | Aplikacja Streamlit | MF | `feature/streamlit-app` | `merged` | #7 | `dfd9dfa` | `07-streamlit-app.md` |
| 08 | Integracja, prototyp działa | MF | `feature/integration` | `merged` | #9 | `6428702` | `08-integration.md` |
| 09 | Walidacja silnika i scenariusze historyczne | AG | `experiment/engine-validation` | `merged` | #10 | `6c19a95` | `09-engine-validation.md` |
| 10 | Kalibracja, wrażliwość i wnioski | MK | `experiment/calibration-sensitivity` | `merged` | #11 | `466ee42` | `10-calibration-sensitivity.md` |
| 11 | Raport Z2 | AG | `docs/report` | `merged` | #12 | `68dc815` | `11-report.md` |
| 12 | Prezentacja (ok. 8 min) | MK | `docs/presentation` | `in review` | | | `12-presentation.md` |
| 13 | README projektu | AG | `docs/readme` | `merged` | #13 | `b5a9866` | `13-readme.md` |

Statusy: `planned`, `in progress`, `in review` (z numerem PR), `merged` (z hashem merge'a).

## Kamienie milowe

| Kamień milowy | Krok | Warunek |
|---|---|---|
| Karta problemu oddana (Z1) | 01 | PDF karty zbudowany i oddany, omówienie 2-3 min gotowe |
| Prototyp działa | 08 | cały przepływ od parametrów do rankingu działa na komputerze każdej osoby |
| Raport oddany (Z2) | 11 | PDF raportu zbudowany i oddany |
| Prezentacja (Z3) | 12 | próba z pomiarem czasu odbyta |

## Zasady przekrojowe

- **Podsumowanie kroku.** Po zakończeniu kroku jego plik `notes/implementation/NN-<slug>.md` zawiera: co moduł robi, jakie przyjęto uproszczenia, do czego użyto GenAI i jak to sprawdzono. Z tych plików korzysta autor raportu w kroku 11. Notatek o krokach nie dopisuje się do `README.md`.
- **Interfejsy.** Sygnatury i formaty danych z kroku 02 obowiązują wszystkie moduły. Zmiana tylko po uzgodnieniu z zespołem, razem z aktualizacją zaślepek.
- **Nazewnictwo.** Warianty A0-A3, kryteria K1-K4 i ich definicje takie same jak w karcie Z1, w kodzie, aplikacji, raporcie i prezentacji.
- **Powtarzalność.** Monte Carlo ze stałym ziarnem, te same ścieżki dla wszystkich 4 reguł. Liczby w raporcie i prezentacji pochodzą z wyjść skryptów (katalog `data/results/` z kroku 10), nie są odczytywane z wykresów.
- **Dokumenty.** Karta Z1: `docs/project-overview/`, raport Z2: `docs/project-report/`, prezentacja Z3: `docs/project-presentation/`. Budowanie skryptem `docs/scripts/build-tex.ps1` (lub `build-tex.sh`).

## Kroki

### Etap 0. Przygotowanie

#### Krok 00. Szkielet repozytorium

- **Branch:** `feature/project-skeleton`. **Osoba:** AG. **Zależy od:** nic. **Czas:** ok. 1 h.
- **Cel:** wspólna struktura katalogów i dokumentów, plan pracy zespołu w repozytorium.
- **Zakres:**
  - `.gitignore`, katalogi `data/`, `src/`, `notes/implementation/`,
  - szablony LaTeX karty Z1, raportu Z2 i prezentacji Z3 w `docs/`, skrypty kompilacji `docs/scripts/build-tex.ps1` i `build-tex.sh`, logo uczelni,
  - roadmapa (ten plik) i graf zależności `notes/dependency-graph.md`.
- **Rezultaty:** szkielet w `main`, roadmapa i graf zależności.
- **Gotowe, gdy:** PR zmergowany, każda osoba widzi swoje kroki w roadmapie.

### Etap 1. Karta problemu

#### Krok 01. Karta problemu Z1 (kamień milowy)

- **Branch:** `docs/problem-card`. **Osoba:** MF (skład w szablonie LaTeX: AG). **Zależy od:** 00. **Czas:** 2-3 h.
- **Cel:** oddana karta problemu decyzyjnego (Zadanie 1).
- **Zakres:**
  - zebrać uwagi zespołu do karty, wprowadzić poprawki, uzupełnić skład grupy,
  - sprawdzić, od kiedy są notowania kandydatów (URTH lub IWDA, AGG lub IEF, GLD) i kursu USD/PLN, wybrać 3 serie z danymi od 2005 r. albo zamienniki i wpisać je do rozdziału o danych,
  - przeliczyć przykład z karty (161,50 PLN podatku, około 30 PLN prowizji) i sprawdzić, czy definicje K1-K4 są jednoznaczne,
  - schemat procesu BPMN według ćwiczenia z wykładu 6: zdarzenie inicjujące, uczestnicy, punkty decyzji, rezultat, przyczyny trudności decyzyjnych. Dołączyć do karty, jeśli prowadzący oczekuje go już w Z1, inaczej przekazać do raportu (krok 11),
  - skład karty w szablonie `docs/project-overview/` z podziałem na rozdziały, zgodnie z zasadami pisania z `docs/CLAUDE.md`,
  - oddać kartę i przygotować 2-3 minuty omówienia na zajęcia.
- **Rezultaty:** `docs/project-overview/project-overview.tex`, rozdziały w `sections/`, bibliografia, PDF.
- **Gotowe, gdy:** PDF buduje się bez ostrzeżeń o niezdefiniowanych odwołaniach i przepełnionych wierszach, karta oddana.

### Etap 2. Implementacja

#### Krok 02. Repozytorium i interfejsy

- **Branch:** `feature/repo-interfaces`. **Osoba:** AG. **Zależy od:** 00. **Czas:** 1-2 h.
- **Cel:** wspólny fundament kodu, dzięki któremu kroki 05-07 ruszają przed końcem kroku 04.
- **Zakres:**
  - godzinne spotkanie zespołu: zatwierdzić strukturę projektu i kontrakty klas,
  - projekt `uv` (`pyproject.toml`, `uv.lock`), pakiet `src/swd/`, katalog `tests/`, plik `app.py`, zależności (pandas, numpy, streamlit, yfinance), ruff, pytest, CI, `README.md` z instrukcją uruchomienia,
  - kontrakty obiektowe z zaślepkami, które zwracają dane w ustalonym formacie (szczegóły w planie kroku):

    ```python
    Params, Rule (A0-A3)                               # parametry inwestora, kody wariantów
    RebalancingRule: BuyAndHold, Calendar, Threshold, CashFlow
    Simulator.run(returns, rule) -> History            # wiersz na miesiąc: value, net_value, 3 wagi, trades, tax, commission
    MonteCarlo(n=500, block=12, months=180, seed=42).paths(returns) -> list[DataFrame]
    Evaluator(params).evaluate(history) -> Metrics     # K1-K4 + CAGR, Sharpe, podatki, prowizje
    VariantResult.summary(), .value_bands()            # percentyle 10, 50, 90 po ścieżkach
    Ahp(matrix) -> weights, cr
    Ranker(weights, mdd_limit).rank(results) -> DataFrame   # results: wiersz na wariant, kolumny K1-K4
    ```

  - tłumaczenia PL/EN aplikacji (`src/swd/locales/`).
- **Rezultaty:** szkielet kodu z zaślepkami i testem dymnym.
- **Gotowe, gdy:** każda osoba uruchamia testy i `app.py` na zaślepkach.

#### Krok 03. Pobranie danych

- **Branch:** `feature/market-data`. **Osoba:** AG. **Zależy od:** 01, 02. **Czas:** 1-2 h.
- **Cel:** jeden plik z miesięcznymi stopami zwrotu 3 klas aktywów w PLN.
- **Zakres:**
  - podpakiet `src/swd/marketdata/` dla tickerów wybranych w kroku 01 (IOO, AGG, GLD): miesięczne ceny skorygowane o dywidendy z Yahoo Finance, przeliczenie na PLN kursem średnim NBP, miesięczne stopy zwrotu, wspólny zakres dat,
  - polecenie `uv run swd-download`, testy na fałszywych źródłach danych (bez sieci).
- **Rezultaty:** `data/returns.csv` (kolumny `date, stocks, bonds, gold`), `data/prices.csv` (ceny w USD i kurs USD/PLN z końca miesiąca).
- **Gotowe, gdy:** pliki powstają jednym poleceniem, zakres dat obejmuje kryzys 2008.

#### Krok 04. Silnik symulacji A0-A3

- **Branch:** `feature/simulation-engine`. **Osoba:** MK. **Zależy od:** 02, 03. **Czas:** 5-7 h.
- **Cel:** przebieg portfela miesiąc po miesiącu dla każdej reguły, z podatkiem i prowizjami.
- **Zakres:**
  - `src/swd/simulate.py`: klasa implementująca `Simulator`, stan portfela (liczba jednostek i koszt nabycia każdej klasy), comiesięczne dopłaty,
  - reguły w `src/swd/rules.py` (zaślepki z kroku 02): A0 bez sprzedaży, A1 rebalansing w styczniu, A2 przy odchyleniu większym niż $\delta$, A3 dopłata do najbardziej niedoważonej klasy,
  - koszty: prowizja procentowa z minimum, pomijanie transakcji poniżej kwoty minimalnej (kwota czeka jako gotówka, kolumna `cash`), podatek 19% od zysku liczony od średniej ceny zakupu (0% dla IKE), kolumna `net_value` po podatku przy likwidacji,
  - testy:
    - przykład z karty (161,50 PLN podatku, około 30 PLN prowizji),
    - A0 bez kosztów: wartość = suma (kwota początkowa $\times$ wzrost ceny),
    - przy podatku 0% kolumny `value` i `net_value` są równe,
    - wagi sumują się do 100%.
- **Rezultaty:** symulator i reguły zgodne z kontraktami z kroku 02, testy.
- **Gotowe, gdy:** testy przechodzą, zaślepki reguł zastąpione.

#### Krok 05. Monte Carlo i wskaźniki K1-K4

- **Branch:** `feature/monte-carlo-metrics`. **Osoba:** MF. **Zależy od:** 02, 03. **Czas:** 2-3 h.
- **Cel:** rozkład wyników każdego wariantu zamiast jednej ścieżki historycznej.
- **Zakres:**
  - `src/swd/montecarlo.py` (`MonteCarlo`): bootstrap blokowy krawędziowy (12-miesięczne bloki z historii), 500 ścieżek, stały seed, te same ścieżki dla wszystkich 4 reguł,
  - `src/swd/metrics.py` (`Evaluator`):
    - K1 wartość netto, K2 maksymalne obsunięcie wartości jednostki (stopy bez wpływu dopłat), K3 średni dryf wag, K4 transakcje na rok,
    - informacyjnie CAGR (IRR netto dopłat i wartości końcowej netto), wskaźnik Sharpe'a (stopa wolna od ryzyka 3,5%), suma podatków i prowizji,
  - agregacja po ścieżkach (`VariantResult`): mediana oraz 10. i 90. percentyl dla każdego wariantu,
  - do czasu kroku 04 testy na `StubSimulator`.
- **Rezultaty:** `MonteCarlo`, `Evaluator` i `VariantResult` zgodne z kontraktami, testy.
- **Gotowe, gdy:** testy przechodzą, wynik powtarzalny przy tym samym ziarnie.

#### Krok 06. AHP i ranking

- **Branch:** `feature/ahp-ranking`. **Osoba:** MF. **Zależy od:** 02. **Czas:** 1-2 h.
- **Cel:** wagi kryteriów z preferencji inwestora i ranking A0-A3.
- **Zakres:**
  - `src/swd/ahp.py` (`Ahp`): macierz porównań 4 $\times$ 4 w skali Saaty'ego, wagi z wektora własnego, współczynnik CR,
  - 3 gotowe profile (ostrożny, zrównoważony, nastawiony na zysk) z CR < 0,10,
  - `Ranker`: normalizacja K1-K4 do 0-1 (kryteria minimalizowane odwrotnie), suma ważona, ranking, flaga przekroczenia limitu MDD,
  - testy referencyjne AHP: macierz spójna odtwarza zadane wagi z CR = 0, macierz cykliczna z analitycznie wyliczoną $\lambda_{max}$ daje oczekiwane CI i CR, tablica RI zgodna z tablicą Saaty'ego.
- **Rezultaty:** `Ahp` i `Ranker` zgodne z kontraktami, testy.
- **Gotowe, gdy:** testy referencyjne AHP przechodzą.

#### Krok 07. Aplikacja Streamlit

- **Branch:** `feature/streamlit-app`. **Osoba:** MF. **Zależy od:** 02, 06. **Czas:** 3-4 h.
- **Cel:** interfejs inwestora od parametrów do rankingu.
- **Zakres:**
  - `app.py`: panel parametrów (kapitał, dopłata, wagi, horyzont, prowizja, konto zwykłe lub IKE, $\delta$, limit MDD),
  - preferencje: wybór gotowego profilu albo 6 porównań parami z bieżącym CR,
  - wyniki: wykres wartości A0-A3 (mediana i pasmo 10-90 percentyla), tabela K1-K4, ranking,
  - `st.cache_data` na wynikach symulacji, żeby zmiana wag nie uruchamiała Monte Carlo od nowa,
  - wszystkie teksty przez `t()` z kluczami w `src/swd/locales/pl.toml` i `en.toml`,
  - do czasu kroku 08 aplikacja działa na zaślepkach.
- **Rezultaty:** `app.py`, `src/swd/ui/`.
- **Gotowe, gdy:** cały przepływ da się przejść w aplikacji na zaślepkach.

#### Krok 08. Integracja, prototyp działa (kamień milowy)

- **Branch:** `feature/integration`. **Osoba:** MF. **Zależy od:** 04, 05, 07. **Czas:** 1-2 h.
- **Cel:** działający prototyp na prawdziwych modułach.
- **Zakres:**
  - podmienić `StubSimulator` na prawdziwy symulator i przejść cały przepływ: parametry, symulacja, wskaźniki, AHP, ranking,
  - sprawdzić czas obliczeń (500 ścieżek $\times$ 4 reguły) i przyspieszyć, jeśli aplikacja reaguje wolno,
  - każdy uruchamia prototyp na swoim komputerze.
- **Rezultaty:** prototyp bez zaślepek.
- **Gotowe, gdy:** prototyp działa u wszystkich trzech osób.

#### Krok 09. Walidacja silnika i scenariusze historyczne

- **Branch:** `experiment/engine-validation`. **Osoba:** AG. **Zależy od:** 04, 05. **Czas:** 2 h.
- **Cel:** potwierdzić poprawność silnika i pokazać zachowanie reguł w kryzysach.
- **Zakres:**
  - podpakiet `src/swd/validation/` i polecenie `uv run swd-validate`, wyniki w `data/results/validation/`,
  - porównać wynik bez podatku i prowizji z kalkulatorem testfol.io na stopach w USD (A0 i A1 z dopłatami i bez, A2 z pasmem 5 p.p.) na trzech poziomach: dane, silnik na tych samych stopach, całość,
  - niezależna implementacja wzorcowa A0-A3 bez kosztów, niezmienniki na 500 ścieżkach Monte Carlo, test średniej ceny zakupu,
  - przebiegi A0-A3 po 60 miesięcy ze startem 2007-10 (kryzys 2008), 2020-01 (pandemia) i 2021-12 (spadki 2022), domyślne parametry,
  - znalezione błędy zgłaszać MK.
- **Rezultaty:** tabele i wykresy walidacji w `data/results/validation/`, opis zgodności z kalkulatorem.
- **Gotowe, gdy:** różnice względem kalkulatora wyjaśnione, błędy silnika poprawione.

#### Krok 10. Kalibracja, wrażliwość i wnioski

- **Branch:** `experiment/calibration-sensitivity`. **Osoba:** MK. **Zależy od:** 08, 09. **Czas:** 2-3 h.
- **Cel:** uzasadnione wartości domyślne i odporność rankingu na założenia.
- **Zakres:**
  - kalibracja $\delta$: wyniki A2 dla 3, 5 i 10 p.p., wybór wartości domyślnej z uzasadnieniem,
  - wrażliwość: prowizja 0% i 0,29%, podatek 19% i 0%, wagi AHP $\pm$10%, inny seed. Czy ranking się zmienia?
  - K4 a zakupy z dopłat: K4 z karty liczy wszystkie transakcje, więc dla A0-A2 wynosi ok. 20-21 na rok i odróżnia praktycznie tylko A3 (krok 08). Porównać ranking z K4 liczonym tylko z transakcji rebalansujących,
  - 3-5 wniosków, np. kiedy konto IKE zmienia ranking i ile kosztuje rebalansing roczny.
- **Rezultaty:** tabele i wykresy w `data/results/`, z których korzystają raport i prezentacja.
- **Gotowe, gdy:** wnioski zapisane w planie kroku, wyniki odtwarzalne skryptem.

### Etap 2. Raport

#### Krok 11. Raport Z2 (kamień milowy)

- **Branch:** `docs/report`. **Osoba:** AG. **Zależy od:** 08, 09, 10. **Czas:** 6-8 h.
- **Cel:** oddany raport z Zadania 2.
- **Zakres:** rozdziały według kryteriów oceny:
  - wybór i uzasadnienie metod (8 pkt): dlaczego symulacja, Monte Carlo (bootstrap blokowy, 500 ścieżek) i AHP, jak kryteria i preferencje wchodzą do modelu, dlaczego nie optymalizacja ani ML,
  - dobór narzędzi i spójność z architekturą (4 pkt): Python, pandas, Streamlit, yfinance i który moduł obsługują, opis architektury, przypadki użycia (2-3), BPMN z kroku 01,
  - implementacja prototypu (12 pkt): opis działania, pseudokod reguł A0-A3, zrzuty ekranu, instrukcja uruchomienia,
  - testowanie, walidacja i kalibracja (4 pkt): wyniki kroków 09 i 10, wnioski, ograniczenia (średnia cena zamiast FIFO, brak rozliczania strat, historia może się nie powtórzyć, uproszczony kurs walutowy),
  - wykorzystanie GenAI: zebrane z podsumowań kroków w `notes/implementation/`,
  - nazwy wariantów i kryteriów takie same jak w karcie Z1,
  - ograniczenie K4: zakupy z dopłat przykrywają różnice w liczbie transakcji między A0, A1 i A2 (krok 08, wynik z kroku 10),
  - odstępstwo od karty Z1 opisane wprost: K2 i limit MDD inwestora dotyczą wartości jednostki (stopy bez wpływu dopłat), a nie salda konta (krok 05),
  - stopa wolna od ryzyka 3,5%: średnia stopa referencyjna NBP ważona czasem (źródło i wynik w `notes/implementation/05-monte-carlo-metrics.md`).
- **Rezultaty:** `docs/project-report/`, PDF.
- **Gotowe, gdy:** PDF buduje się bez ostrzeżeń, raport oddany.

### Etap 3. Prezentacja

#### Krok 12. Prezentacja (ok. 8 min, kamień milowy)

- **Branch:** `docs/presentation`. **Osoba:** MK. **Zależy od:** 11. **Czas:** 2-3 h.
- **Cel:** prezentacja projektu na zajęciach.
- **Zakres:**
  - około 8 slajdów, mniej więcej minuta na slajd: problem i decydent, warianty i kryteria, architektura, metody, zrzuty ekranu aplikacji, wyniki, walidacja i ograniczenia, wnioski,
  - treść, tabele i wykresy z raportu (krok 11) i katalogu `data/results/` (krok 10),
  - jedna próba z pomiarem czasu przed prezentacją.
- **Rezultaty:** `docs/project-presentation/`, PDF.
- **Gotowe, gdy:** próba odbyta, prezentacja mieści się w czasie.
