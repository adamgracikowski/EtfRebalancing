# Krok 13. README projektu

Status: zmergowany (PR #13, merge `b5a9866`). Commity: `4b6ac17 add readme plan`, merge `origin/main` z PR #14 (przeniesienie `wyniki/` do `data/results/`), `6046340 fix results paths in readme plan`, `64108d2 add readme figures`, `289dda0 rewrite readme`, `7562ef0 mark readme in review`, `fix review findings`. Branch `docs/readme` z `origin/main` (merge PR #11: `466ee42`), równolegle z PR #12 (raport Z2).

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
- PR #13 jest mergowany przed PR #12. Oba zmieniają w grafie zależności linię `class ... done` i sąsiednie wiersze tabeli (kroki 10 i 11), więc konflikt rozwiązuje się na branchu `docs/report` przy merge'u `main`.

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

## Wykonanie

- Wykresy: skrypt w scratchpadzie wywołuje `scenario_figure`, `delta_figure` i `costs_tax_figure` z `lang="en"`. Wykresy kalibracji powstają ze średnich z per-seed CSV w `data/results/calibration/` (`seed_mean`, jak w `swd-calibrate`), wykres kryzysu 2008 z `ScenarioRunner` na `data/returns.csv`. Ten sam skrypt z `lang="pl"` daje pliki PNG identyczne bajt w bajt z `data/results/`, więc odtworzenie z CSV jest wierne.
- Zrzuty: aplikacja z `?lang=en`, okno 1600 x 1000, parametry domyślne, profil zrównoważony (domyślny jest ostrożny), limit obsunięcia 25%. Rekomendacja A3 z wynikiem 0,764 jak w raporcie. Pasek narzędzi Streamlit, ikona linku przy tytule i pasek przewijania ukryte przed zrzutem. Zakładki *Preferences* i *Results* jako zrzuty panelu zakładki, *Ranking* jako cały ekran z panelem bocznym.
- README: liczby z wyników przykładu, walidacji, kryzysów, kalibracji i wrażliwości przepisane z raportu i sprawdzone skryptem (każda liczba z sekcji opisowych występuje w `docs/project-report/sections/*.tex`). Awatary `images.weserv.nl` zwracają HTTP 200 i okrągły PNG. Render przez `gh api markdown` sprawdzony w przeglądarce: obrazy, tabele, sekcje `<details>`, autorzy.

### Poprawki po przeglądzie (uwagi AG)

- Nagłówek: tytuł, opis, badges i linki do sekcji przed zrzutem aplikacji.
- About skrócone do jednego akapitu, notka o braku porady inwestycyjnej bez zmian.
- Zrzuty zakładek *Preferences* i *Results* z marginesem 28 x 32 px wokół treści i wyrównaną wysokością (oba 1140 x 958 px), bez śladu najechania myszą na suwak i bez paska podkreślenia zakładki.
- Results: tabela przykładu bez kolumny prowizji, cztery kluczowe wnioski, jeden wykres widoczny (podatek i prowizje), kryzys 2008 i kalibracja progu w zwijanej sekcji. Bez wariantów "co jeśli", tabeli walidacji i listy ograniczeń.
- Quick start: link do instalacji uv, cztery polecenia i jedno zdanie o danych i języku. Bez opisu obsługi aplikacji.
- Authors: tylko awatary z imieniem i nazwiskiem, bez zakresu prac i informacji o przedmiocie.

### Odstępstwa od planu

- `src/swd/locales/en.toml`: skrócone dwie angielskie etykiety osi wykresu kalibracji (`thousand PLN` na `k PLN`), bo po angielsku etykiety osi Y w lewej kolumnie nachodziły na siebie. Polskie teksty i wykresy w `data/results/` bez zmian.
- Badge CI ładuje się tylko dla zalogowanych członków repozytorium, bo repozytorium jest prywatne. Statyczne badges shields.io działają zawsze.
- Linki do PDF raportu działają po merge'u PR #12.
