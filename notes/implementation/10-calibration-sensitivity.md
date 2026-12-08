# Krok 10. Kalibracja, wrażliwość i wnioski

Status: w review (PR #11). Commity: `ad97a02 add calibration and sensitivity plan`, `d7c55d0 implement calibration and sensitivity module`, `85bfae1 generate calibration outputs and conclusions`. Branch `experiment/calibration-sensitivity` z `origin/main` (merge PR #9: `6428702`).

## Context

Prototyp działa na pełnym silniku `PortfolioSimulator` (krok 08, PR #9), a sam silnik został zwalidowany względem implementacji wzorcowej, niezmienników bilansu i kalkulatora testfol.io (krok 09, PR #10). Krok 10 dostarcza uzasadnienie domyślnego progu $\delta$ w regule progowej A2 (3, 5 i 10 p.p.), bada odporność rankingu A0-A3 na kluczowe założenia modelu (podatek 19% vs IKE 0%, prowizja 0,29% vs 0%, zaburzenia wag AHP o $\pm$10%, zmiana ziarna Monte Carlo oraz definicja nakładu pracy K4) i zapisuje odtwarzalne tabele oraz wykresy w `wyniki/calibration/` do raportu Z2 (krok 11) i prezentacji Z3 (krok 12).

## Decyzje (uzgodnione)

| Temat | Decyzja |
|---|---|
| Organizacja kodu | Podpakiet `src/swd/calibration/` (jedna odpowiedzialność na plik, nie re-eksportowany w `swd/__init__.py`), polecenie `uv run swd-calibrate`, testy w `tests/calibration/`, wyniki w `wyniki/calibration/` |
| Kandydaci $\delta$ | Główne porównanie i ranking dla $\delta \in \{3, 5, 10\}$ p.p. (`CALIBRATION_DELTAS`, zgodnie z kartą Z1), a krzywa kompromisu K1-K3 i częstości rebalansingu na rozszerzonej siatce `DELTA_GRID = (2, 3, 4, 5, 7, 10, 15)` p.p. na tle reguł A0, A1 i A3 (dla konta zwykłego 19% i IKE 0%) |
| Koszty i podatek | Siatka $2 \times 2$: podatek `19%` (konto zwykłe) vs `0%` (IKE) $\times$ prowizja `0,29%` (min. `5 PLN`) vs `0%` (min. `0 PLN`), ranking dla wszystkich 3 profili AHP (`cautious`, `balanced`, `growth`) |
| Wagi AHP $\pm$10% | Dla każdego z 3 profili i każdego kryterium $i \in \{\text{K1}, \text{K2}, \text{K3}, \text{K4}\}$ zmiana względna $w_i \cdot 1{,}10$ oraz $w_i \cdot 0{,}90$ z renormalizacją całego wektora wag do sumy 1, sprawdzona na koncie zwykłym i IKE |
| Ziarna Monte Carlo | Porównanie domyślnego `seed = 42` z 4 niezależnymi ziarnami `CALIBRATION_SEEDS = (42, 7, 123, 2026, 9999)` po 500 ścieżek dla wszystkich 3 profili |
| Definicje K4 | Trzy warianty na tych samych symulacjach (konto zwykłe i IKE, 3 profile): (1) `card` — wszystkie transakcje w roku (zgodnie z kartą Z1), (2) `rebalancing_only` — tylko transakcje w miesiącach pełnego rebalansingu ze sprzedażą (`rule.rebalances == True`, stąd `A0 = 0`, `A3 = 0`), (3) `active_decisions` — aktywne decyzje alokacyjne ponad stały podział dopłaty (`A0 = 0`, `A1` i `A2` = transakcje w miesiącach rebalansingu, `A3` = comiesięczne zakupy kierowane po miesiącu startowym, ok. 11,93/rok) |
| Wykresy | Matplotlib bez `pyplot`, styl raportu z `swd.validation.plots` (`report_style`, `save_figure`, szerokość 15 cm, Latin Modern Roman 9 pt, formaty PNG i PDF bez metadanych daty, teksty przez `t()`) |

## Uproszczenia

- Analiza wrażliwości zmienia po jednym czynniku naraz (lub w siatce $2 \times 2$ dla podatku i prowizji) przy domyślnych parametrach portfela (`100 000 PLN` kapitału początkowego, `1 000 PLN`/mies. dopłaty, horyzont 15 lat, wagi `60/30/10`, `min_trade = 500 PLN`). Przy zerowych dopłatach rola reguły A3 sprowadza się do A0.
- W wariantach `rebalancing_only` i `active_decisions` w miesiącach pełnego rebalansingu (`rule.rebalances == True` w A1 i A2) wszystkie zlecenia z danego miesiąca traktowane są jako część operacji rebalansingu, ponieważ symulator łączy bieżącą dopłatę ze środkami ze sprzedaży w jedno zlecenie na klasę aktywów.
- Zaburzenia wag AHP ($\pm$10%) są nakładane bezpośrednio na końcowy wektor wag profilu i renormalizowane do sumy 1 (standardowa lokalna analiza wrażliwości sumy ważonej), bez ponownego zaokrąglania macierzy porównań do dyskretnej skali Saaty'ego.

## Struktura

```
src/swd/calibration/
  __init__.py      # re-eksport publicznych klas, stałych i funkcji
  trades.py        # RecordedRule, RuleEvaluation, evaluate_rule, evaluate_rules (pomiar 3 wariantów K4)
  delta.py         # CALIBRATION_DELTAS, DELTA_GRID, DeltaCalibrationResult, calibrate_delta
  sensitivity.py   # COST_TAX_CASES, AHP_FACTORS, CALIBRATION_SEEDS, funkcje analizy wrażliwości
  plots.py         # delta_figure, costs_tax_figure, ahp_figure, k4_figure
  cli.py           # main(argv): --data-dir, --out-dir, --paths, --workers
tests/calibration/
  test_trades.py, test_delta.py, test_sensitivity.py, test_calibration_plots.py, test_calibration_cli.py
wyniki/calibration/
  delta_metrics.csv, delta_ranking.csv, delta_calibration.png|pdf
  costs_tax_metrics.csv, costs_tax_ranking.csv, costs_tax_sensitivity.png|pdf
  ahp_weights.csv, ahp_sensitivity.png|pdf
  seeds.csv
  k4_definitions.csv, k4_sensitivity.png|pdf
```

## Wykonanie

Wszystkie liczby poniżej pochodzą bezpośrednio z plików CSV wygenerowanych poleceniem `uv run swd-calibrate` na danych `data/returns.csv` (264 miesiące, 500 ścieżek po 180 miesięcy, `seed = 42` poza testem ziaren, czas pełnego wygenerowania 40 przebiegów po 500 ścieżek i 4 wykresów: ok. 93 s).

### 1. Kalibracja progu $\delta$ w regule A2 (`delta_metrics.csv`, `delta_ranking.csv`)

Konto zwykłe (`19%` podatku, prowizja `0,29%` min. `5 PLN`):

| Reguła / próg | K1 p50 [PLN] | K2 p50 [%] | K3 śr. [p.p.] | K4 karta [szt./rok] | Rebal. [szt./rok] | Zlecenia rebal. [szt./rok] | Podatek p50 [PLN] | Prowizje p50 [PLN] | Miejsce (ostr. / zrów. / zysk) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| A0 (`BuyAndHold`) | 681 286 | 20,95 | 9,80 | 20,40 | 0,00 | 0,00 | 0 | 1 804 | 4 / 3 / 2 |
| A1 (`Calendar`) | 636 955 | 20,78 | 2,39 | 20,90 | 1,00 | 2,73 | 14 833 | 2 560 | — (punkt odniesienia) |
| A3 (`CashFlow`) | 657 803 | 20,53 | 4,34 | 12,13 | 0,00 | 0,00 | 0 | 1 184 | 1 / 1 / 1 |
| A2 ($\delta = 3$ p.p.) | 629 855 | 20,85 | 1,68 | 21,16 | 1,26 | 3,69 | 19 045 | 2 856 | 3 / 4 / 4 (za A1) |
| **A2 ($\delta = 5$ p.p.)** | **637 866** | **20,65** | **2,51** | **20,80** | **0,58** | **1,72** | **15 586** | **2 648** | **2 / 2 / 3 (przed A1)** |
| A2 ($\delta = 10$ p.p.) | 657 280 | 20,71 | 4,71 | 20,55 | 0,17 | 0,52 | 11 355 | 2 344 | 2 / 2 / 3 (zdomin. przez A3) |

Na koncie IKE (`0%` podatku) zachodzi ta sama relacja między kandydatami:

- dla $\delta = 3$ p.p. A2 rebalansuje `1,25` razy w roku (K1 `724 258 PLN`, K3 `1,67 p.p.`) i przegrywa z A1 we wszystkich 3 profilach (miejsca 3 / 3 / 4),
- dla $\delta = 5$ p.p. A2 rebalansuje `0,58` razy w roku (K1 `732 200 PLN`, K2 `20,45%` — najniższe ze wszystkich wariantów, K3 `2,47 p.p.`), wyprzedza A1 we wszystkich 3 profilach i zrównuje się wynikiem z liderem A3 w profilu ostrożnym (`0,74771` wobec `0,74776`),
- dla $\delta = 10$ p.p. A2 rebalansuje tylko `0,17` razy w roku (K1 `752 469 PLN`, K3 `4,63 p.p.`), ale z powodu wysokiego dryfu spada w profilu ostrożnym na 3. miejsce za A1 (`0,621` wobec `0,739`).

### 2. Wrażliwość na podatek i prowizje (`costs_tax_metrics.csv`, `costs_tax_ranking.csv`)

| Wariant kosztów | K1 p50: A0 / A1 / A2 / A3 [tys. PLN] | Ostrożny (1–4) | Zrównoważony (1–4) | Nastawiony na zysk (1–4) |
|---|---|---|---|---|
| Zwykłe (19%, prow. 0,29%) | 681,3 / 637,0 / 637,9 / 657,8 | **A3** > A2 > A1 > A0 | **A3** > A2 > A0 > A1 | **A3** > A0 > A2 > A1 |
| Zwykłe (19%, prow. 0%) | 685,1 / 642,1 / 643,9 / 659,6 | **A3** > A2 > A1 > A0 | **A3** > A2 > A1 > A0 | **A3** > A0 > A2 > A1 |
| IKE (0%, prow. 0,29%) | 776,1 / 730,4 / 732,2 / 746,9 | **A3** ≈ A2 > A1 > A0 | **A3** > A2 > A1 > A0 | **A0** > A3 > A2 > A1 |
| IKE (0%, prow. 0%) | 780,4 / 736,5 / 737,4 / 748,9 | **A2** > A3 > A1 > A0 | **A3** > A2 > A1 > A0 | **A0** > A3 > A2 > A1 |

### 3. Wrażliwość na wagi AHP $\pm$10% (`ahp_weights.csv`) i ziarno MC (`seeds.csv`)

- **Wagi AHP $\pm$10%:**
  - Konto zwykłe: w **24 na 24** zaburzenia (3 profile $\times$ 4 kryteria $\times$ $\pm$10%) zwycięzca (`A3`) pozostaje bez zmian. Jedyna zmiana na dalszych pozycjach to zamiana miejsc 3 i 4 między `A0` (`0,334`) i `A1` (`0,345`) dla `balanced` przy `K1 -10%`.
  - Konto IKE: profile `balanced` (zwycięzca `A3`) i `growth` (zwycięzca `A0`) mają **0 zmian** całego porządku w 16 zaburzeniach. W profilu `cautious` bazowa różnica między `A3` (`0,74776`) a `A2` (`0,74771`) wynosi `0,00005`, więc 4 z 8 zaburzeń (`K1 -10%`, `K2 +10%`, `K3 +10%`, `K4 -10%`) przesuwają `A2` na 1. miejsce.
- **Ziarno Monte Carlo (`42, 7, 123, 2026, 9999`, konto zwykłe):**
  - Kierunek K1 (`A0 > A3 > A2 > A1`), K3 (`A1 < A2 < A3 < A0`) i K4 (`A3 < A0 < A2 < A1`) jest **identyczny we wszystkich 5 ziarnach**.
  - W profilu `cautious` `A3` wygrywa w **5/5** ziaren, w `balanced` w **4/5** ziaren (w `seed = 2026` wygrywa `A0`: `0,708` vs `0,692`), natomiast w `growth` w 4/5 ziaren wygrywa `A0` (w `seed = 42` wygrywa `A3`: `0,655` vs `0,605`). Przyczyną wahań między `A0` i `A3` w `growth` jest bardzo wąski rozstęp mediany K2 między wszystkimi czterema regułami (`0,3–0,7 p.p.`), który normalizacja min-max rozciąga na pełny przedział `[0, 1]`.

### 4. Definicja K4 a zakupy z dopłat (`k4_definitions.csv`)

Wartości K4 [szt./rok]: `card` (`A0 = 20,40`, `A1 = 20,90`, `A2 = 20,80`, `A3 = 12,13`), `rebalancing_only` (`A0 = 0`, `A3 = 0`, `A2 = 1,72`, `A1 = 2,73`), `active_decisions` (`A0 = 0`, `A2 = 1,72`, `A1 = 2,73`, `A3 = 11,93`).

| Konto | Profil | Karta Z1 (`card`) | Tylko rebalansing (`rebalancing_only`) | Aktywne decyzje (`active_decisions`) |
|---|---|---|---|---|
| Zwykłe (19%) | Ostrożny | **A3** (0,842) > A2 (0,607) > A1 > A0 | **A3** (0,842) > A2 (0,641) > A1 > A0 | **A3** (0,747) > A2 (0,688) > A1 > A0 |
| Zwykłe (19%) | Zrównoważony | **A3** (0,764) > A2 (0,442) > A0 > A1 | **A3** (0,764) > A2 (0,482) > A0 > A1 | **A3** (0,655) > A2 (0,534) > A0 > A1 |
| Zwykłe (19%) | Nastawiony na zysk | **A3** (0,655) > A0 (0,605) > A2 > A1 | **A0** (0,705) > A3 (0,655) > A2 > A1 | **A0** (0,705) > A3 (0,549) > A2 > A1 |
| IKE (0%) | Ostrożny | **A3** (0,748) ≈ A2 (0,748) > A1 > A0 | **A2** (0,782) > A3 (0,748) > A1 > A0 | **A2** (0,828) > A1 (0,737) > A3 > A0 |
| IKE (0%) | Zrównoważony | **A3** (0,668) > A2 (0,552) > A1 > A0 | **A3** (0,668) > A2 (0,591) > A1 > A0 | **A2** (0,644) > A1 (0,563) > A3 > A0 |
| IKE (0%) | Nastawiony na zysk | **A0** (0,605) > A3 (0,558) > A2 > A1 | **A0** (0,705) > A3 (0,558) > A2 > A1 | **A0** (0,705) > A3 (0,453) > A2 > A1 |

## Wnioski (do raportu Z2 i prezentacji Z3)

1. **Uzasadnienie domyślnego progu $\delta = 5$ p.p. w regule A2.** Próg `3 p.p.` jest zbyt ciasny dla danych miesięcznych: wywołuje średnio `1,26` rebalansingu rocznie (częściej niż reguła kalendarzowa A1), generuje najwyższy podatek (`19 045 PLN`) i najniższe K1 (`629 855 PLN`), przez co przegrywa z A1 we wszystkich profilach. Próg `10 p.p.` jest z kolei zbyt szeroki (`0,17` rebalansingu/rok): dopuszcza średni dryf K3 = `4,71 p.p.` — gorszy niż pasywne kierowanie dopłat A3 (`4,34 p.p.`) — i na koncie zwykłym jest w sensie Pareto zdominowany przez A3 na wszystkich czterech kryteriach K1-K4. Wartość `5 p.p.` stanowi wyraźny punkt kompromisu: ogranicza dryf do poziomu niemal równego A1 (`2,51` wobec `2,39 p.p.`) przy o 42% rzadszym rebalansingu (`0,58` zdarzenia/rok) i wyprzedza A1 w każdym profilu inwestora zarówno na koncie zwykłym, jak i na IKE.
2. **Koszt rebalansingu ze sprzedażą wynika z podatku i utraconej premii za akcje, a nie z prowizji.** W 15-letnim horyzoncie na koncie zwykłym coroczny rebalansing A1 obniża medianę wartości końcowej netto o `44 331 PLN` względem A0 (`0,61 p.p.` CAGR rocznie) i o `20 849 PLN` względem A3. Z tego `14 833 PLN` to podatek zapłacony przed likwidacją (tracący dalsze składanie procentu), podczas gdy dodatkowe prowizje względem A0 wynoszą zaledwie `756 PLN`. Całkowite zniesienie prowizji (`0,29% -> 0%`) na koncie zwykłym nie zmienia zwycięzcy w żadnym z trzech profili.
3. **Konto IKE zmienia rekomendację dla inwestora nastawionego na zysk i zrównuje A2 z A3 dla inwestora ostrożnego.** Zwolnienie z podatku podnosi medianę K1 wszystkich reguł o `89–95 tys. PLN`. W profilu `growth` przejście na IKE zmienia lidera z `A3` na `A0` (`0,605` wobec `0,558`), ponieważ cały nieopodatkowany zysk z dryfu w stronę akcji zostaje w portfelu. W profilu `cautious` usunięcie podatku od sprzedaży podnosi wynik `A2` z `0,607` do `0,748`, praktycznie zrównując go z `A3` (a przy zerowej prowizji na IKE `A2` wygrywa samodzielnie: `0,745` wobec `0,708`).
4. **Wysoka odporność lokalna na wagi AHP ($\pm$10%), ale wrażliwość min-max na wąski rozstęp K2 między ziarnami MC.** Na koncie zwykłym zaburzenia wag AHP o $\pm$10% nie zmieniają zwycięzcy w żadnym z 24 przypadków, a na IKE zmieniają go wyłącznie tam, gdzie `A2` i `A3` już bazowo remisują (`cautious`). Między niezależnymi ziarnami Monte Carlo porządek K1, K3 i K4 jest całkowicie niezmienny, jednak rozstęp mediany obsunięcia K2 między A0-A3 wynosi zaledwie `0,3–0,7 p.p.` — normalizacja min-max rozciąga tę różnicę na pełną skalę `0–1`, co w profilu `growth` potrafi przełączyć 1. miejsce między bliskimi sobie `A0` i `A3`. To istotne ograniczenie normalizacji min-max do omówienia w raporcie.
5. **Definicja K4 z karty faworyzuje A3 przy regularnych dopłatach, ale na koncie zwykłym nie podważa jego wygranej u inwestorów kontrolujących ryzyko.** Ponieważ w A0-A2 comiesięczna dopłata `1 000 PLN` jest dzielona na trzy klasy aktywów, K4 z karty wynosi ok. `20,4–20,9` transakcji/rok wobec `12,1` w A3 (jedna klasa w miesiącu). Po zastąpieniu K4 liczbą transakcji rebalansujących (`0` dla A0, `1,72` dla A2, `2,73` dla A1 i `0` albo `11,93` dla A3) na koncie zwykłym w profilach `cautious` i `balanced` nadal wygrywa `A3` (decydent unika podatku Belki). Natomiast w profilu `growth` na koncie zwykłym zwycięzcą staje się `A0` (brak kary za stały podział dopłaty), a na koncie IKE przy liczeniu aktywnych decyzji (`active_decisions`) na 1. miejsce w profilach `cautious` i `balanced` awansuje `A2` (`1,72` rebalansujących transakcji w roku wobec `11,93` ręcznych zakupów w A3).

## Wykorzystanie GenAI i weryfikacja

- **Do czego użyto GenAI:** zaprojektowanie struktury podpakietu `src/swd/calibration/` (analogicznie do `swd.validation`), implementacja proxy `RecordedRule` zliczającego transakcje w miesiącach pełnego rebalansingu bez naruszania kontraktu `PortfolioSimulator`, budowa funkcji analizy wrażliwości (`delta.py`, `sensitivity.py`), wykresów w stylu raportu (`plots.py`) i CLI `swd-calibrate`, a także napisanie testów jednostkowych w `tests/calibration/`.
- **Jak zweryfikowano poprawność:**
  - test zgodności `evaluate_rule` z produkcyjnym `swd.pipeline.run_variant` (identyczne tabele `VariantSummary` i wektory kryteriów `K1-K4` co do bita),
  - testy własności domenowych: monotoniczność liczby rebalansingów i dryfu K3 względem $\delta$, zachowanie proporcji pozostałych wag i sumy równej 1 w `perturb_weight`, zerowe podatki i prowizje w wariancie `ike_zero_commission`, suma wkładów kryteriów równa `score` w analizie K4,
  - kontrola wizualna wygenerowanych wykresów PNG pod kątem czytelności osi, czcionki Latin Modern Roman 9 pt i braku nachodzenia etykiet oraz powtarzalność wyjść z `uv run swd-calibrate`.

## Podkroki i commity

Każdy commit po sprawdzeniu `ruff check`, `ruff format --check` i `pytest`.

| Commit | Ścieżki |
|---|---|
| `add calibration and sensitivity plan` | `notes/implementation/10-calibration-sensitivity.md`, `notes/implementation-roadmap.md`, `notes/implementation/08-integration.md` |
| `implement calibration and sensitivity module` | `src/swd/calibration/`, `src/swd/locales/pl.toml`, `src/swd/locales/en.toml`, `pyproject.toml`, `tests/calibration/` |
| `generate calibration outputs and conclusions` | `wyniki/calibration/`, `README.md` |
| `mark calibration and sensitivity in review` | `notes/implementation-roadmap.md`, `notes/dependency-graph.md`, `notes/implementation/10-calibration-sensitivity.md` |

## Pliki

- `src/swd/calibration/trades.py`: `RecordedRule`, `RuleEvaluation`, `evaluate_rule`, `evaluate_rules`, trzy definicje K4 (`K4_MODES`),
- `src/swd/calibration/delta.py`: `CALIBRATION_DELTAS`, `DELTA_GRID`, `DeltaCalibrationResult`, `calibrate_delta`,
- `src/swd/calibration/sensitivity.py`: `COST_TAX_CASES`, `AHP_FACTORS`, `CALIBRATION_SEEDS`, `costs_tax_sensitivity`, `ahp_sensitivity`, `seed_sensitivity`, `k4_sensitivity`, `perturb_weight`,
- `src/swd/calibration/plots.py`: wykresy `delta_figure`, `costs_tax_figure`, `ahp_figure`, `k4_figure` (szerokość 15 cm, Latin Modern Roman 9 pt, PNG i PDF),
- `src/swd/calibration/cli.py`, `pyproject.toml`: polecenie `swd-calibrate`,
- `src/swd/locales/pl.toml`, `src/swd/locales/en.toml`: etykiety wykresów w sekcji `[calibration]`,
- `tests/calibration/`: 17 testów jednostkowych, wykresów (PL/EN) i CLI,
- `wyniki/calibration/`: 7 tabel CSV oraz 4 wykresy w formatach PNG i PDF,
- `README.md`: dokumentacja `uv run swd-calibrate` i układu katalogów.
