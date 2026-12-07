# Krok 08. Integracja, prototyp działa

Status: w review (PR #9). Commity: `7b1fa50 add integration plan`, `bf992ec add variant pipeline`, `39534d1 run app on portfolio simulator`, `3768997 remove stub simulator`. Branch `feature/integration` z `origin/main` (merge PR #8: `c844f38`). Przed merge: potwierdzenie AG i MK, że prototyp działa u nich (lista kroków w opisie PR).

## Zakres

Aplikacja z kroku 07 liczy wyniki na prawdziwym silniku z kroku 04 (`PortfolioSimulator`) zamiast na zaślepce. Cały przepływ: parametry, Monte Carlo, symulacja A0-A3, wskaźniki K1-K4, AHP, ranking.

- `src/swd/pipeline.py` (nowy): jeden przebieg wariantu (ścieżki Monte Carlo, symulator, `Evaluator`, agregacja) i równoległe liczenie kilku wariantów w procesach. Używany przez `app.py`, a w krokach 09-10 przez skrypty eksperymentów,
- `app.py`: wyniki z `pipeline`, pula procesów trzymana przez cały czas działania serwera, informacja o danych zamiast komunikatu o zaślepkach,
- `src/swd/simulate.py`: usunięty `StubSimulator`, testy przechodzą na `PortfolioSimulator` z zerowymi kosztami.

```mermaid
flowchart LR
    F["Formularz<br/>Przelicz"] --> C["simulate<br/>st.cache_data"]
    C --> P["run_variants<br/>pula 4 procesów"]
    P --> V0["run_variant A0"] & V1["run_variant A1"] & V2["run_variant A2"] & V3["run_variant A3"]
    V0 & V1 & V2 & V3 --> S["VariantSummary x 4"]
    S --> R["Ranker, wykresy, tabele"]
```

## Pomiary przed integracją

Dane `data/returns.csv`, domyślne `Params`, 500 ścieżek po 180 miesięcy, lokalnie (6 rdzeni, Windows):

| Wariant | Zaślepka [s] | `PortfolioSimulator` [s] |
|---|---:|---:|
| A0 | 2,3 | 2,8 |
| A1 | 2,4 | 3,1 |
| A2 | 2,7 | 3,5 |
| A3 | 2,9 | 3,4 |
| Razem, po kolei | 10,2 | 12,7 |
| Razem, 4 procesy (z uruchomieniem procesów) | | 5,3 |

- symulacja to ok. 70% czasu, `Evaluator` ok. 25%, agregacja ok. 4%, generowanie ścieżek 0,05 s,
- w symulatorze dominuje narzut małych operacji numpy (3 klasy aktywów) w pętli po miesiącach, a `Threshold.rebalances` jest wołane dwa razy na miesiąc. Optymalizacja pętli silnika nie wchodzi w ten krok (kod MK), można ją zgłosić jako osobne zadanie,
- uruchomienie 4 procesów kosztuje ok. 1,3 s, dlatego aplikacja trzyma jedną pulę przez cały czas działania serwera.

## Decyzje

| Temat | Decyzja |
|---|---|
| Przyspieszenie | Równolegle w procesach (`ProcessPoolExecutor`) w module pakietu `src/swd/pipeline.py`, bez zmian w kodzie silnika |
| Start procesów | Kontekst `spawn` na każdym systemie: na Linuksie (CI) domyślny `fork` w procesie z wątkami Streamlit daje `DeprecationWarning`, który przy `pytest -W error` jest błędem |
| Zaślepka | `StubSimulator` usunięty z pakietu. Testy, które go używały, przechodzą na `PortfolioSimulator` z `Params` bez prowizji, podatku i kwoty minimalnej (MK sprawdził, że wyniki są wtedy takie same) |
| Komunikat | Zamiast "Wersja na zaślepkach" linia o danych: zakres miesięcy w `returns.csv`, 500 ścieżek po horyzont lat, bloki 12 miesięcy |
| Cache | Jedna funkcja `simulate(returns, params)` w `st.cache_data` (do 32 wyników) dla wszystkich 4 wariantów naraz. Zmiana $\delta$ liczy więc wszystkie 4 warianty (ok. 4 s równolegle) zamiast samego A2 (3,5 s po kolei) |
| K4 | Definicja z karty Z1 bez zmian, uwaga dla zespołu niżej |

## API `src/swd/pipeline.py`

```python
def run_variant(returns, params, code, montecarlo=None) -> VariantSummary
    # ścieżki MonteCarlo(months=params.months) (albo podany montecarlo), PortfolioSimulator,
    # Evaluator, VariantResult(...).aggregate()

def run_variants(returns, params, codes=tuple(Rule), montecarlo=None, executor=None)
    -> dict[str, VariantSummary]
    # executor=None: po kolei w bieżącym procesie, inaczej każdy wariant jako zadanie executora

def process_pool(workers=None) -> ProcessPoolExecutor
    # kontekst spawn, domyślnie min(4, liczba rdzeni) procesów
```

Każdy proces generuje ścieżki sam (to samo ziarno, więc te same ścieżki dla wszystkich reguł), zamiast przesyłać 500 tabel między procesami. Parametr `montecarlo` pozwala skryptom z kroku 10 zmienić ziarno lub liczbę ścieżek.

## Ryzyka

- **Procesy pod Streamlit.** Przy `spawn` proces potomny importuje moduł główny rodzica. Funkcja robocza leży w pakiecie (`swd.pipeline.run_variant`). Gdy pula się zepsuje (`BrokenProcessPool`), aplikacja liczy po kolei i pokazuje wynik, a nie błąd. Wynik sprawdzenia w sekcji Wykonanie.
- **Czas testów.** AppTest uruchamia teraz prawdziwy silnik: pierwszy przebieg ok. 5-6 s z pulą, kolejne z cache. Testy `pipeline` na małym Monte Carlo (np. 5 ścieżek po 24 miesiące).

## Uwaga dla zespołu: K4

Według karty Z1 K4 to liczba wszystkich transakcji w roku, także zakupów z comiesięcznych dopłat. Przy domyślnych parametrach (krok 04) K4 wynosi ok. 20,4 (A0), 20,9 (A1), 20,8 (A2) i 12,1 (A3) transakcji na rok: zakupy z dopłat przykrywają różnice w rebalansingu. Po normalizacji min-max K4 odróżnia praktycznie tylko A3 od reszty, a karta zakłada, że A2 ma "rzadkie transakcje". Definicja zostaje, temat trafia do kroku 10 (wrażliwość, np. K4 liczone tylko z transakcji rebalansujących) i do ograniczeń w raporcie (krok 11).

## Podkroki i commity

Każdy commit po `uv run ruff check`, `uv run ruff format --check` i `uv run pytest` i po approve.

| Commit | Ścieżki |
|---|---|
| `add integration plan` | ten plik, `notes/implementation-roadmap.md` (krok 04 `merged` `c844f38`, krok 08 `in progress`, punkt o K4 w krokach 10 i 11), `notes/dependency-graph.md` (S04 `done`), `notes/implementation/04-simulation-engine.md` (tylko linia statusu) |
| `add variant pipeline` | `src/swd/pipeline.py`, `src/swd/__init__.py`, `tests/test_pipeline.py` |
| `run app on portfolio simulator` | `app.py`, `src/swd/locales/pl.toml`, `en.toml` (`app.data_notice` zamiast `app.stub_notice`), `src/swd/ui/charts.py`, `tests/test_app.py`, `README.md` |
| `remove stub simulator` | `src/swd/simulate.py`, `src/swd/__init__.py`, `tests/test_interfaces.py`, `tests/test_metrics.py`, `tests/test_simulate.py` |
| `mark integration in review` (po push i PR) | roadmapa, ten plik, `notes/dependency-graph.md` (S08 `done`) |

## Testy i weryfikacja

- `tests/test_pipeline.py`: `run_variant` zwraca `VariantSummary` z kryteriami K1-K4, `run_variants` po kolei i w puli procesów daje identyczne tabele, kolejność i klucze wyników zgodne z `codes`, warianty liczone na tych samych ścieżkach (A0 z `run_variant` równe A0 policzonemu ręcznie na `MonteCarlo.paths`),
- `tests/test_app.py`: obecne testy przechodzą na prawdziwym silniku, informacja o danych w obu językach, zmiana typu konta na IKE zmienia K1 (koszty i podatek wpływają teraz na wyniki), reguły liczą się w procesach roboczych (brak ostrzeżenia o awaryjnym liczeniu),
- pomiar czasu w aplikacji: pierwsze uruchomienie, Przelicz z nowymi parametrami, zmiana $\delta$, powrót do wyliczonych parametrów (cache),
- ręcznie w przeglądarce w PL i EN: cały przepływ, wyniki różnią się między wariantami, ostrzeżenie przy limicie MDD,
- prototyp uruchomiony u AG i MK: w opisie PR lista kroków (`uv sync`, `uv run streamlit run app.py`) i prośba o potwierdzenie w komentarzu.

## Wykonanie

- **Pula procesów psuła się po cichu.** Streamlit uruchamia `app.py` jako moduł `__main__`, więc procesy robocze importowały `app.py` jako swój moduł główny i każdy próbował uruchomić całą aplikację (a w niej kolejną pulę). Pula kończyła się `BrokenProcessPool`, a awaryjne liczenie po kolei ukrywało błąd: testy przechodziły, tylko wolniej. Poprawka: `main()` w `if __name__ == "__main__"` (w procesie roboczym moduł ma nazwę `__mp_main__`). Awaryjne liczenie zapisuje teraz ostrzeżenie w logu `swd.app`, a test `test_rules_run_in_worker_processes` sprawdza, że go nie ma. Bez poprawki test nie przechodzi (sprawdzone),
- **Etykiety na końcu linii wykresu wartości usunięte** (`src/swd/ui/charts.py`). Na zaślepce A1-A3 miały te same wartości, a na prawdziwym silniku mediany A0-A3 różnią się o kilka procent (637-681 tys. PLN), więc 4 etykiety nachodziły na siebie. Warianty rozróżniają legenda i tooltip,
- **Referencja bez kosztów w testach.** Pętla `StubSimulator` przeniesiona do `tests/test_simulate.py` jako `frictionless_frame`, więc test zgodności `PortfolioSimulator` bez kosztów z prostą symulacją zostaje,
- **Czasy** (dane z `data/returns.csv`, domyślne `Params`, 6 rdzeni, Windows):

| Przebieg | Czas [s] |
|---|---:|
| 4 reguły po kolei (`run_variants` bez executora) | 13,9 |
| Pierwsze przeliczenie po starcie (uruchomienie puli) | 5,2 |
| Przeliczenie z nowymi parametrami (pula działa) | 3,9 |
| Zmiana $\delta$ (wszystkie 4 reguły) | 4,3 |
| Przelicz w przeglądarce, od kliknięcia do wyników | ok. 4,7 |

- **Zgodność z krokiem 04.** K1 (mediana) w aplikacji dla domyślnych parametrów: 681 286 (A0), 636 955 (A1), 637 866 (A2), 657 803 (A3) PLN, tak samo jak w tabeli z notatki kroku 04,
- **Ranking na prawdziwym silniku** (profil ostrożny): A3 0,842, A2 0,607, A1 0,469, A0 0,166. Na wykresie wkładów K4 pojawia się tylko przy A3 (uwaga o K4 wyżej),
- **Testy:** 231 (było 188 po kroku 07 i 230 przed testem puli w aplikacji), `pytest` ok. 30 s. Najdłuższe: pierwszy przebieg AppTest ok. 7,6 s (uruchomienie puli i 4 reguły), Przelicz z IKE ok. 4,5 s,
- sprawdzone ręcznie w przeglądarce (okno 1400 x 900) w PL i EN: informacja o danych, rekomendacja, wykres, tabela K1-K4, ranking, Przelicz z innym typem konta, brak ostrzeżeń w logu serwera,
- **Po review (AG):**
  - merge `origin/main` (krok 09, PR #10) z rozwiązaniem konfliktów w notatkach: S08 i S09 wykonane, wiersz 09 w roadmapie `merged` z `6c19a95`, status w `09-engine-validation.md`,
  - aplikacja buduje jedną instancję `MonteCarlo` i przekazuje ją do `simulate` i `run_variants`, więc informacja o danych pokazuje te ustawienia, na których liczone są wyniki. `st.cache_data` nie haszuje zwykłej klasy, więc kluczem cache są jej ustawienia (`hash_funcs={MonteCarlo: vars}`). Ponowne uruchomienie z tymi samymi parametrami trwa 0,2 s, z nowymi ok. 4,2 s,
  - testy po merge: 266.

## Pliki

- `src/swd/pipeline.py` (nowy): `run_variant`, `run_variants`, `process_pool`,
- `app.py`: `simulate` na `pipeline`, pula procesów w `st.cache_resource`, informacja o danych z tej samej instancji `MonteCarlo`, która liczy wyniki, `main()` tylko w module `__main__`, ostrzeżenie w logu przy awaryjnym liczeniu po kolei,
- `src/swd/ui/charts.py`: wykres wartości bez etykiet na końcu linii,
- `src/swd/simulate.py`, `src/swd/__init__.py`: bez `StubSimulator`, eksport `pipeline`,
- `src/swd/locales/pl.toml`, `en.toml`: `app.data_notice`,
- `tests/test_pipeline.py` (nowy), `tests/test_app.py` (informacja o danych, IKE, pula procesów), `tests/test_interfaces.py`, `tests/test_metrics.py` (na `PortfolioSimulator`), `tests/test_simulate.py` (`frictionless_frame` zamiast `StubSimulator`),
- `README.md`: czas przeliczenia, przykład `run_variants` w skrypcie, `pipeline` w opisie struktury.

## Gotowe, gdy

Aplikacja liczy wyniki na `PortfolioSimulator` bez zaślepek, przeliczenie trwa najwyżej kilka sekund, testy przechodzą, a prototyp działa u wszystkich trzech osób.
