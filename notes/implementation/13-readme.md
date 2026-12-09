# Krok 13. README projektu

Status: w trakcie. Branch `docs/readme` z `origin/main` (merge PR #11: `466ee42`), równolegle z PR #12 (raport Z2).

## Context

Dotychczasowe `README.md` to techniczna instrukcja (setup, polecenia CLI, lista plików CSV), bez grafiki i bez opisu problemu decyzyjnego. Raport Z2 (`docs/project-report/`) zawiera opis problemu, metody, zrzuty aplikacji oraz wyniki walidacji, kalibracji i wrażliwości. Krok 13 zastępuje README angielską wizytówką projektu: grafika z aplikacji i badges na początku, opis problemu i metody, kluczowe wyniki z raportu, instalacja i uruchomienie, autorzy w okrągłych miniaturach.

Wszystkie obrazy w repozytorium mają polskie teksty, dlatego README dostaje własne angielskie grafiki w `docs/readme/`. Funkcje wykresów przyjmują już parametr `lang` (`scenario_figure`, `delta_figure`, `costs_tax_figure`), a aplikacja przełącza się na angielski przez `?lang=en`, więc kod pakietu się nie zmienia.

## Decyzje (uzgodnione)

| Temat | Decyzja |
|---|---|
| Grafika na początku | Angielski zrzut zakładki *Ranking* (`?lang=en`, okno 1600 x 1000 jak w raporcie) |
| Wykresy | Angielskie wersje generowane skryptem w scratchpadzie z istniejących funkcji, bez zmian w `src/` i `data/results/`: kryzys 2008, kalibracja progu $\delta$, wrażliwość na podatek i prowizje |
| Autorzy | Awatary GitHub przez proxy `images.weserv.nl` z `mask=circle`, bez plików w repozytorium |
| Zakres treści | Prezentacja projektu i skrót techniczny, pliki wynikowe CLI w zwijanych sekcjach `<details>` |
| Badges | Status CI (GitHub Actions) i statyczne shields.io: Python 3.13, uv, Streamlit, NumPy, pandas, Ruff |
| Diagram | Mermaid, przepływ danych od notowań do rankingu |
| Grafiki | Katalog `docs/readme/` |
| Branch | `docs/readme` z `origin/main`, niezależny od PR #12 |

## Uproszczenia i zależności

- Liczby w README pochodzą wyłącznie z tabel i tekstu raportu (`docs/project-report/sections/*.tex`), bez nowych obliczeń.
- Wykresy kalibracji są odtwarzane ze średnich z per-seed CSV w `data/results/calibration/` tak jak w `swd-calibrate` (`seed_mean`), bez ponownego liczenia Monte Carlo. Wykres kryzysu 2008 liczy `ScenarioRunner` na `data/returns.csv`.
- README linkuje PDF raportu, który trafi do `main` z PR #12, więc link działa dopiero po jego merge'u. W grafie zależności to zależność miękka, krok 13 zależy formalnie od 08, 09 i 10.
- Kolumna "Odblokowuje" kroku 10 w tabeli zależności zostaje bez 13, bo PR #12 zmienia sąsiedni wiersz. Do uzupełnienia po merge'u obu PR.

## Podkroki i commity

1. Plan kroku, wiersz w roadmapie, węzeł w grafie zależności. Commit `add readme plan`: `notes/implementation/13-readme.md`, `notes/implementation-roadmap.md`, `notes/dependency-graph.md`.
2. Angielskie wykresy i zrzuty aplikacji w `docs/readme/` (`app-ranking.png`, `app-preferences.png`, `app-results.png`, `crisis-2008.png`, `delta-calibration.png`, `costs-tax-sensitivity.png`). Commit `add readme figures`: `docs/readme/*.png`.
3. Nowe `README.md`. Commit `rewrite readme`: `README.md`, ten plan (przebieg).

Poza commitami: skrypt generujący wykresy (scratchpad), `CLAUDE.md`, `.claude/`.

## Weryfikacja

- Render README przez `gh api markdown` (tryb `gfm`) i podgląd w przeglądarce: obrazy, tabele, układ autorów. Diagram Mermaid sprawdzany na github.com po pushu.
- Adresy awatarów `images.weserv.nl` zwracają HTTP 200 i `image/png`.
- Wszystkie ścieżki względne w README istnieją.
- Każda liczba w README ma odpowiednik w raporcie.
- Wykresy wygenerowane tym samym skryptem z `lang="pl"` zgadzają się wizualnie z plikami w `data/results/`.
