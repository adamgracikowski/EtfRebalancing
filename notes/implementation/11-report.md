# Krok 11. Raport Z2

Status: w toku. Branch `docs/report` z `origin/main` (merge PR #11: `466ee42`).

## Context

Prototyp SWD jest gotowy i zweryfikowany: integracja (krok 08), walidacja silnika i scenariusze kryzysowe (krok 09), kalibracja progu $\delta$ i wrażliwość rankingu (krok 10, PR #11 zmergowany jako `466ee42`, roadmapa jeszcze pokazuje `in review`). Krok 11 to raport z Zadania 2 w `docs/project-report/`. Wymagania prowadzącego są w `notes/report.md` (6 bloków: wstęp, implementacja, weryfikacja, interpretacja, wdrożenie, organizacja pracy). Raport realizuje wszystkie punkty, ale w kolejności narracji: problem, metoda, jak działa, czy działa poprawnie, co z tego wynika. Nacisk na architekturę i pokazanie działania systemu diagramami, język naturalny według `docs/CLAUDE.md`.

Stan wyjściowy: `docs/project-report/project-report.tex` i `references.bib` są puste, `sections/` ma tylko `.gitkeep`. Preambuła, strona tytułowa i konwencje są w `docs/project-overview/project-overview.tex`.

## Decyzje (uzgodnione)

| Temat | Decyzja |
|---|---|
| Układ | 7 rozdziałów, wszystkie punkty z `notes/report.md` pokryte, kolejność pod narrację (mapowanie niżej) |
| Tytuły | naturalne, bez nawiasów i ukośników, lista niżej, szlifowane przy każdym rozdziale |
| Objętość | ok. 15-20 stron treści (bez strony tytułowej, spisu treści, bibliografii, dodatku) |
| Diagramy TikZ | BPMN procesu decyzyjnego, architektura komponentów, przepływ danych |
| Zrzuty ekranu | Playwright na lokalnie uruchomionej aplikacji, okno 1400 x 900, PL, parametry przykładu, PNG w `docs/project-report/figures/` |
| Przykład decyzyjny | domyślne `Params` (100 000 PLN, 1 000 PLN/mies., 60/30/10, 15 lat, konto zwykłe), profil zrównoważony, potem "co jeśli": IKE oraz profile ostrożny i nastawiony na zysk. Liczby ziarna 42 ze skryptu, odporność `k/5` z `wyniki/calibration/robustness_*.csv` |
| Treść karty Z1 | krótkie przypomnienie: tabela A0-A3 i tabela K1-K4 (kierunek, definicja w jednym zdaniu), wzór tylko dla K2 (odstępstwo), reszta odwołaniem do karty |
| Strona tytułowa | "Raport z realizacji prototypu" |
| Instrukcja uruchomienia | dodatek na końcu: listing poleceń i krótki opis |
| Wdrożenie | wszystkie 6 punktów krótko (ok. 2 strony), koszty jako kategorie, bez wymyślonych kwot |
| GenAI | podrozdział pisany na końcu, treść poda użytkownik (kto, jaki system, zakres) |

## Struktura raportu

Pliki: `docs/project-report/sections/NN-<nazwa>.tex`, `\input` w `project-report.tex`, dodatek `sections/a1-running.tex`.

1. **Wprowadzenie** (`01-introduction`)
   - Problem decyzyjny i decydent: inwestor, portfel ETF, koszt rebalansingu, kluczowe pytanie, tabela A0-A3,
   - Proponowane rozwiązania: symulacja + Monte Carlo + AHP w jednym przepływie, tabela K1-K4,
   - Przebieg procesu decyzyjnego: **diagram BPMN** (tory Inwestor, SWD, dom maklerski, zdarzenia: założenie portfela, przegląd roczny, bramki: CR < 0,10, limit MDD, akceptacja rankingu, pętla korekty preferencji),
   - Podział pracy między systemem a inwestorem: automatyzacja, wspomaganie, decyzja człowieka, wartość dla inwestora i domu maklerskiego.
2. **Dobór metod** (`02-methods`)
   - Symulacja reguł rebalansingu: krok miesięczny, podatek od średniej ceny zakupu, prowizja z minimum, kwota minimalna,
   - Scenariusze Monte Carlo: bootstrap blokowy krawędziowy, bloki 12 mies., 500 ścieżek, wspólne ścieżki dla A0-A3, stałe ziarno,
   - Ważenie kryteriów metodą AHP: macierz 4 x 4, wektor własny, CR, 3 profile, normalizacja min-max, suma ważona, flaga MDD,
   - Odrzucone podejścia: optymalizacja (nie ma jednej funkcji celu, decyzja dyskretna z 4 wariantów), ML (brak etykiet, ryzyko przeuczenia na 22 latach danych),
   - Zmiany względem karty problemu: K2 i limit MDD na wartości jednostki (wzór), stopa wolna od ryzyka 3,5% (źródło z `05-monte-carlo-metrics.md`), agregacja po ścieżkach.
3. **Budowa prototypu** (`03-prototype`)
   - Architektura systemu: **diagram komponentów** (warstwa danych: `marketdata`, `data`, warstwa modelu: `MonteCarlo`, `PortfolioSimulator` + `RebalancingRule`, `Evaluator`, `Ahp`, `Ranker`, warstwa aplikacji: `app.py`, `ui`, `pipeline` z pulą procesów i `st.cache_data`, narzędzia offline: `swd-validate`, `swd-calibrate`), kontrakty (Protocol, niezmienne wyniki),
   - Dane wejściowe i ich przepływ: Yahoo (IOO, AGG, GLD), NBP USD/PLN, `prices.csv`, `returns.csv` (264 mies.), **diagram przepływu danych** z typami na strzałkach (`DataFrame` stóp, 500 ścieżek, `History`, `Metrics`, `VariantSummary`, macierz 4 x 4, ranking),
   - Parametry modelu: tabela `Params` z wartościami domyślnymi i ich źródłem (karta, kalibracja $\delta$),
   - Symulacja portfela krok po kroku: pseudokod (`algorithm`) pętli miesięcznej i decyzji reguł A0-A3,
   - Prezentacja rekomendacji: zrzuty ekranu (formularz i preferencje, wyniki, ranking), uzasadnienie rekomendacji (wkłady kryteriów, CR, ostrzeżenie MDD), czas przeliczenia,
   - Narzędzia informatyczne: Python, pandas, NumPy, Streamlit, Altair, matplotlib, yfinance, API NBP, uv, ruff, pytest, który moduł obsługują i dlaczego.
4. **Weryfikacja działania** (`04-verification`)
   - Testy automatyczne: rodzaje testów (przykład z karty 161,50 PLN, niezmienniki, testy referencyjne AHP, aplikacja), bez liczby testów i CI (`docs/CLAUDE.md`),
   - Walidacja silnika symulacji: implementacja wzorcowa, niezmienniki na 500 ścieżkach, testfol.io na 3 poziomach (wykres `calculator/differences`),
   - Zachowanie reguł w kryzysach: 3 scenariusze, wykres `scenarios/crisis_2008`, tabela z `summary.csv`,
   - Kalibracja progu rebalansingu: $\delta \in \{3, 5, 10\}$ p.p., wykres `delta_calibration`, uzasadnienie 5 p.p.,
   - Wrażliwość rankingu na dane i preferencje: podatek i prowizja (wykres `costs_tax_sensitivity`), wagi AHP $\pm$10%, ziarno, definicja K4 (wykres `k4_sensitivity`), ocena adekwatności rozwiązania.
5. **Przykład działania systemu** (`05-example`)
   - Przypadek decyzyjny: domyślny inwestor, profil zrównoważony, wyniki K1-K4 i ranking,
   - Interpretacja wyników: dlaczego wygrywa dana reguła (wkłady kryteriów), co jeśli IKE, co jeśli inny profil, odporność `k/5`,
   - Ograniczenia i źródła niepewności: średnia cena zamiast FIFO, brak rozliczania strat, historia 22 lat, jedna seria kursu, min-max na wąskim rozstępie K2, K4 przykryte zakupami z dopłat, rozdzielczość 500 ścieżek.
6. **Wdrożenie systemu** (`06-deployment`)
   - Warunki wdrożenia i integracja: narzędzie dla inwestora albo usługa domu maklerskiego, aktualizacja danych, konto u brokera poza zakresem,
   - Ryzyka i koszty: ryzyko modelu i danych, odpowiedzialność za rekomendację, kategorie kosztów,
   - Korzyści i ocena efektów: korzyści ekonomiczne i pozaekonomiczne, wskaźniki oceny.
7. **Organizacja pracy zespołu** (`07-team`)
   - Podział zadań: tabela osób i kroków z roadmapy,
   - Wykorzystanie generatywnej sztucznej inteligencji: treść od użytkownika plus sekcje GenAI z notatek kroków 02-10,
   - Elementy przygotowane samodzielnie.
- **Dodatek A. Uruchomienie prototypu** (`a1-running`): listing `uv sync`, `uv run swd-download`, `uv run streamlit run app.py`, `uv run swd-validate`, `uv run swd-calibrate` z krótkim opisem.

Mapowanie wymagań prowadzącego: wstęp 1.1-1.4 i 2 (adekwatność metody), implementacja 3, weryfikacja 4, interpretacja 5, wdrożenie 6, organizacja 7.

## Źródła treści i liczb

- Karta Z1: `docs/project-overview/sections/*.tex` (role, warianty, kryteria, profile, architektura z Rysunku 1, uproszczenia),
- notatki kroków `notes/implementation/02-10*.md` (moduły, decyzje, liczby, GenAI),
- wyniki: `wyniki/validation/` (reference, invariants, calculator, scenarios), `wyniki/calibration/` (12 CSV, 4 wykresy, średnie po 5 ziarnach),
- liczby przykładu: skrypt w scratchpadzie (`run_variants(load_returns(), Params(), executor=process_pool())`, `Ahp.from_profile(...)`, `Ranker(...).rank(...)`) dla konta zwykłego i IKE oraz 3 profili, wynik zapisany w notatce kroku jako liczby ze skryptu,
- liczby z CSV przepisywane skryptem (nie z wykresów), zaokrąglenia według `docs/CLAUDE.md`.

## Konwencje (z `docs/CLAUDE.md`)

Forma bezosobowa, naturalny język, każde zdanie coś mówi, rozdział otwierają 1-2 zdania o zawartości, bez średników, `siunitx` z przecinkiem dziesiętnym, `figure`/`table` `[H]`, diagramy TikZ w `\ifrysunki`, etykiety `sec:`/`fig:`/`tab:`/`alg:`/`lst:` każda przywołana, terminy angielskie przy pierwszym użyciu, bibliografia `biblatex` dopisywana przy pierwszym cytowaniu. Bez CI, liczby testów, URL repozytorium. Wykresy z `wyniki/` w wersji PDF (`\graphicspath{{../../wyniki/}{figures/}}`), szerokość `\textwidth`.

## Tryb pracy i commity

Tryb wybrany dla tego kroku (zamiast approve po każdym podkroku):

1. Commit planu (po approve planu).
2. Piszę wszystkie rozdziały, dodatek i zrzuty ekranu bez przerw na approve, w kolejności 1-7 i dodatek. Każdy rozdział po napisaniu: build (`pwsh -NoProfile -File docs/scripts/build-tex.ps1 docs/project-report/project-report.tex -Keep`, grep `Overfull|undefined|Citation` w logu, usunięcie `.latexbuild/`), kontrola średników i etykiet, przejrzenie stron PDF (Read). Podrozdział o GenAI zostaje jako miejsce do uzupełnienia, chyba że wcześniej dostanę treść.
3. Pełne przejrzenie całości przeze mnie (spójność nazw A0-A3 i K1-K4 z kartą, liczby względem CSV i skryptu, objętość w wersji `\rysunkifalse`), potem informacja, że całość gotowa do czytania.
4. Użytkownik czyta całość i zgłasza poprawki, iterujemy do skutku (bez commitów w trakcie).
5. Na sygnał użytkownika: commity źródeł i PDF, push, PR (`/pr-description --create`), roadmapa `in review`, graf S11 `done`.

Poza commitami: `CLAUDE.md`, `.claude/`.

| # | Commit | Ścieżki |
|---|---|---|
| 0 | `add report plan` | `notes/implementation/11-report.md`, `notes/implementation-roadmap.md` (krok 10 `merged` #11 `466ee42`, krok 11 `in progress`), `notes/implementation/10-calibration-sensitivity.md` (linia statusu), `notes/report.md` (wymagania prowadzącego) |
| 1 | `add project report` (na sygnał) | `docs/project-report/project-report.tex`, `references.bib`, `sections/*.tex`, `figures/*.png`, notatka kroku (wykonanie, liczby przykładu ze skryptu) |
| 2 | `build report pdf` (na sygnał) | `docs/project-report/project-report.pdf` |
| 3 | `fix review findings` (na żądanie) | według uwag |
| 4 | `mark report in review` (po push i PR) | roadmapa (`in review`, PR), notatka (lista commitów), graf (S11 `done`) |

Zrzuty ekranu (przy rozdziale 3): `uv run streamlit run app.py` w tle, Playwright (`browser_resize` 1400 x 900, `browser_navigate` na `localhost:8501/?lang=pl`, profil zrównoważony, Przelicz, przełączanie zakładek, `browser_take_screenshot`), proces aplikacji zamknięty po zrzutach. Te same parametry co w przykładzie z rozdziału 5.

## Weryfikacja

- PDF buduje się bez `Overfull`, `undefined` i błędów cytowań,
- każda etykieta przywołana, brak `;` poza matematyką i TikZ,
- liczby w tekście zgodne z CSV i wyjściem skryptu przykładu (sprawdzenie skryptem przed oddaniem do czytania),
- nazwy A0-A3 i K1-K4 oraz definicje zgodne z kartą Z1,
- objętość treści 15-20 stron, strony przejrzane w PDF.
