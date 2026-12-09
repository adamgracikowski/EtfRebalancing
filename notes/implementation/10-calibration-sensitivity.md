# Krok 10. Kalibracja, wrażliwość i wnioski

Status: zmergowany (PR #11, merge `466ee42`). Commity: `ad97a02 add calibration and sensitivity plan`, `d7c55d0 implement calibration and sensitivity module`, `85bfae1 generate calibration outputs and conclusions`, `2ddc73d mark calibration and sensitivity in review` + poprawka wieloziarnowa po review H1. Branch `experiment/calibration-sensitivity` z `origin/main` (merge PR #9: `6428702`).

## Context

Prototyp działa na pełnym silniku `PortfolioSimulator` (krok 08, PR #9), a sam silnik został zwalidowany względem implementacji wzorcowej, niezmienników bilansu i kalkulatora testfol.io (krok 09, PR #10). Krok 10 dostarcza uzasadnienie domyślnego progu $\delta$ w regule progowej A2 (3, 5 i 10 p.p.), bada odporność rankingu A0-A3 na kluczowe założenia modelu (podatek 19% vs IKE 0%, prowizja 0,29% vs 0%, zaburzenia wag AHP o $\pm$10%, zmiana ziarna Monte Carlo oraz definicja nakładu pracy K4) i zapisuje odtwarzalne tabele oraz wykresy w `data/results/calibration/` do raportu Z2 (krok 11) i prezentacji Z3 (krok 12).

Wszystkie analizy są powtarzane dla każdego z 5 niezależnych ziaren `CALIBRATION_SEEDS = (42, 7, 123, 2026, 9999)` po 500 ścieżek, a każdy wniosek podaje liczbę ziaren (z 5), w których zachodzi. Wykresy prezentują średnie z 5 ziaren, natomiast tabele `robustness_*.csv` zliczają zwycięzców i relacje między regułami osobno na każdym ziarnie.

## Decyzje (uzgodnione)

| Temat | Decyzja |
|---|---|
| Organizacja kodu | Podpakiet `src/swd/calibration/` (jedna odpowiedzialność na plik, nie re-eksportowany w `swd/__init__.py`), polecenie `uv run swd-calibrate`, testy w `tests/calibration/`, wyniki w `data/results/calibration/` |
| Powtarzanie po ziarnach | Każda analiza (kalibracja $\delta$, koszty/podatek, wagi AHP $\pm$10%, definicje K4) uruchamiana dla wszystkich 5 ziaren `CALIBRATION_SEEDS = (42, 7, 123, 2026, 9999)` po 500 ścieżek (`robustness.py`); tabele główne mają kolumnę `seed`, tabele `robustness_*.csv` zliczają wyniki po ziarnach, a wykresy przedstawiają średnie z 5 ziaren |
| Kandydaci $\delta$ | Główne porównanie i ranking dla $\delta \in \{3, 5, 10\}$ p.p. (`CALIBRATION_DELTAS`, zgodnie z kartą Z1), a krzywa kompromisu K1-K3 i częstości rebalansingu na rozszerzonej siatce `DELTA_GRID = (2, 3, 4, 5, 7, 10, 15)` p.p. na tle reguł A0, A1 i A3 (dla konta zwykłego 19% i IKE 0%) |
| Koszty i podatek | Siatka $2 \times 2$: podatek `19%` (konto zwykłe) vs `0%` (IKE) $\times$ prowizja `0,29%` (min. `5 PLN`) vs `0%` (min. `0 PLN`), ranking dla wszystkich 3 profili AHP (`cautious`, `balanced`, `growth`) |
| Wagi AHP $\pm$10% | Dla każdego z 5 ziaren, 3 profili i każdego kryterium $i \in \{\text{K1}, \text{K2}, \text{K3}, \text{K4}\}$ zmiana względna $w_i \cdot 1{,}10$ oraz $w_i \cdot 0{,}90$ z renormalizacją całego wektora wag do sumy 1, sprawdzona na koncie zwykłym i IKE |
| Definicje K4 | Trzy warianty na tych samych symulacjach (5 ziaren, konto zwykłe i IKE, 3 profile): (1) `card` — wszystkie transakcje w roku (zgodnie z kartą Z1), (2) `rebalancing_only` — tylko transakcje w miesiącach pełnego rebalansingu ze sprzedażą (`rule.rebalances == True`, stąd `A0 = 0`, `A3 = 0`), (3) `active_decisions` — aktywne decyzje alokacyjne ponad stały podział dopłaty (`A0 = 0`, `A1` i `A2` = transakcje w miesiącach rebalansingu, `A3` = comiesięczne zakupy kierowane po miesiącu startowym, ok. 11,93/rok) |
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
  robustness.py    # SeedRun, run_seed, run_seeds, stack, winner_counts, ahead_counts, ahp_winner_changes, seed_mean
  plots.py         # delta_figure, costs_tax_figure, ahp_figure, k4_figure
  cli.py           # main(argv): --data-dir, --out-dir, --paths, --seeds, --workers
tests/calibration/
  test_trades.py, test_delta.py, test_sensitivity.py, test_robustness.py, test_calibration_plots.py, test_calibration_cli.py
data/results/calibration/
  delta_metrics.csv, delta_ranking.csv, delta_calibration.png|pdf
  costs_tax_metrics.csv, costs_tax_ranking.csv, costs_tax_sensitivity.png|pdf
  ahp_weights.csv, ahp_sensitivity.png|pdf
  seeds.csv
  k4_definitions.csv, k4_sensitivity.png|pdf
  robustness_delta_vs_a1.csv, robustness_delta_winners.csv, robustness_costs_tax_winners.csv,
  robustness_ahp_changes.csv, robustness_k4_winners.csv
```

## Wykonanie

Wszystkie liczby poniżej pochodzą bezpośrednio z plików CSV wygenerowanych poleceniem `uv run swd-calibrate` na danych `data/returns.csv` (264 miesiące, 5 niezależnych ziaren `42, 7, 123, 2026, 9999` po 500 ścieżek po 180 miesięcy; pełne wygenerowanie 12 tabel CSV i 4 wykresów: ok. 454 s). Tabele metryk podają średnią po 5 ziarnach, a kolumny rankingowe dokładną liczbę ziaren z 5.

### 1. Kalibracja progu $\delta$ w regule A2 (`delta_metrics.csv`, `delta_ranking.csv`, `robustness_delta_vs_a1.csv`)

Konto zwykłe (`19%` podatku, prowizja `0,29%` min. `5 PLN`, średnie po 5 ziarnach):

| Reguła / próg | K1 p50 [PLN] | K2 p50 [%] | K3 śr. [p.p.] | K4 karta [szt./rok] | Rebal. [szt./rok] | Zlecenia rebal. [szt./rok] | Podatek p50 [PLN] | Prowizje p50 [PLN] | A2 przed A1 (ostr. / zrów. / zysk) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| A0 (`BuyAndHold`) | 689 622 | 19,79 | 9,77 | 20,40 | 0,00 | 0,00 | 0 | 1 804 | — |
| A1 (`Calendar`) | 651 406 | 20,02 | 2,39 | 20,90 | 1,00 | 2,73 | 15 039 | 2 577 | — (punkt odniesienia) |
| A3 (`CashFlow`) | 664 698 | 19,60 | 4,24 | 12,13 | 0,00 | 0,00 | 0 | 1 184 | — |
| A2 ($\delta = 3$ p.p.) | 646 522 | 20,15 | 1,68 | 21,16 | 1,26 | 3,70 | 19 332 | 2 854 | **0/5 / 0/5 / 0/5** (zawsze za A1) |
| **A2 ($\delta = 5$ p.p.)** | **654 141** | **20,04** | **2,51** | **20,81** | **0,59** | **1,74** | **15 885** | **2 646** | **2/5 / 2/5 / 5/5** (remis z A1 w szumie MC) |
| A2 ($\delta = 10$ p.p.) | 666 449 | 19,99 | 4,70 | 20,55 | 0,17 | 0,52 | 11 379 | 2 343 | 3/5 / 5/5 / 5/5 (dryf gorszy niż A3 w 5/5) |

Na koncie IKE (`0%` podatku, średnie po 5 ziarnach):

- dla $\delta = 3$ p.p.: K1 `743 595 PLN`, K2 `19,88%`, K3 `1,67 p.p.`, `1,25` rebal./rok — A2 przegrywa z A1 we wszystkich **0/5 / 0/5 / 0/5** profilach (łącznie z kontem zwykłym **0/30** przypadków),
- dla $\delta = 5$ p.p.: K1 `751 402 PLN`, K2 `19,87%`, K3 `2,48 p.p.`, `0,58` rebal./rok — A2 wyprzedza A1 w **2/5** (`cautious`), **3/5** (`balanced`) i **4/5** (`growth`) ziaren; przy różnicy mediany K1 rzędu `0,4–0,5%` i K2 rzędu `0,02–0,05 p.p.` A1 i A2 ($\delta = 5$ p.p.) są nierozróżnialne w granicach szumu Monte Carlo dla 500 ścieżek,
- dla $\delta = 10$ p.p.: K1 `762 237 PLN`, K2 `19,78%`, K3 `4,63 p.p.`, `0,17` rebal./rok — wyprzedza A1 w **2/5** (`cautious`), **4/5** (`balanced`), **5/5** (`growth`), lecz w **5/5** ziaren ma wyższy dryf K3 niż bezkosztowe A3 (`4,63` wobec `4,24 p.p.`).

### 2. Wrażliwość na podatek i prowizje (`costs_tax_metrics.csv`, `costs_tax_ranking.csv`, `robustness_costs_tax_winners.csv`)

Średnia mediana K1 po 5 ziarnach oraz liczba zwycięstw w 5 ziarnach (`wins/5`):

| Wariant kosztów | K1 p50 śr.: A0 / A1 / A2 / A3 [tys. PLN] | Ostrożny (zwycięzcy / 5) | Zrównoważony (zwycięzcy / 5) | Nastawiony na zysk (zwycięzcy / 5) |
|---|---|---|---|---|
| Zwykłe (19%, prow. 0,29%) | 689,6 / 651,4 / 654,1 / 664,7 | **A3** (5/5) | **A3** (4/5), A0 (1/5) | **A0** (4/5), A3 (1/5) |
| Zwykłe (19%, prow. 0%) | 693,5 / 656,4 / 659,4 / 667,2 | **A3** (5/5) | **A3** (4/5), A0 (1/5) | **A0** (4/5), A3 (1/5) |
| IKE (0%, prow. 0,29%) | 786,6 / 747,3 / 751,4 / 755,4 | **A3** (5/5) | **A3** (4/5), A0 (1/5) | **A0** (5/5) |
| IKE (0%, prow. 0%) | 791,0 / 753,0 / 756,5 / 758,3 | **A3** (4/5), A2 (1/5) | **A3** (3/5), A0 (2/5) | **A0** (5/5) |

### 3. Wrażliwość na wagi AHP $\pm$10% (`ahp_weights.csv`, `robustness_ahp_changes.csv`) i ziarno MC (`seeds.csv`)

- **Wagi AHP $\pm$10% (5 ziaren $\times$ 3 profile $\times$ 8 zaburzeń = 120 testów na typ konta):**
  - Konto zwykłe: zwycięzca zmienia się tylko w **1 na 120** zaburzeń (`0/40` w `cautious`, `0/40` w `growth`, `1/40` w `balanced` dla `seed = 2026`).
  - Konto IKE: zwycięzca zmienia się w **5 na 120** zaburzeń (`0/40` w `growth`, `1/40` w `balanced` dla `seed = 123`, oraz `4/40` w `cautious` — wszystkie 4 przypadki pochodzą wyłącznie z niemal dokładnego remisu `A3`/`A2` na nietypowym `seed = 42`, podczas gdy na pozostałych 4 ziarnach w `cautious` na IKE jest **0/32** zmian zwycięzcy).
- **Ziarno Monte Carlo (`42, 7, 123, 2026, 9999`, konto zwykłe):**
  - Porządek K1 (`A0 > A3 > A2 > A1`), K3 (`A1 < A2 < A3 < A0`) i K4 (`A3 < A0 < A2 < A1`) jest **identyczny we wszystkich 5/5 ziaren**.
  - Rozstęp mediany obsunięcia K2 między A0–A3 wynosi w poszczególnych ziarnach zaledwie `0,42–0,66 p.p.` (średnio `19,60–20,04%`). Normalizacja min-max rozciąga tę małą różnicę na cały przedział `[0, 1]`, dlatego w `growth` na koncie zwykłym `A0` wygrywa w **4/5** ziaren (`seed = 42` jest jedynym ziarnem z wygraną `A3`), a w `balanced` `A3` wygrywa w **4/5** ziaren (`seed = 2026` daje `A0`). W `cautious` `A3` wygrywa w **5/5** ziaren na obu typach kont.

### 4. Definicja K4 a zakupy z dopłat (`k4_definitions.csv`, `robustness_k4_winners.csv`)

Średnie wartości K4 po 5 ziarnach [szt./rok]: `card` (`A0 = 20,40`, `A1 = 20,90`, `A2 = 20,81`, `A3 = 12,13`), `rebalancing_only` (`A0 = 0`, `A3 = 0`, `A2 = 1,74`, `A1 = 2,73`), `active_decisions` (`A0 = 0`, `A2 = 1,74`, `A1 = 2,73`, `A3 = 11,93`).

Liczba zwycięstw w 5 ziarnach (`wins/5`):

| Konto | Profil | Karta Z1 (`card`) | Tylko rebalansing (`rebalancing_only`) | Aktywne decyzje (`active_decisions`) |
|---|---|---|---|---|
| Zwykłe (19%) | Ostrożny | **A3** (5/5) | **A3** (5/5) | **A3** (4/5), A0 (1/5) |
| Zwykłe (19%) | Zrównoważony | **A3** (4/5), A0 (1/5) | **A3** (3/5), A0 (2/5) | **A0** (3/5), A3 (2/5) |
| Zwykłe (19%) | Nastawiony na zysk | **A0** (4/5), A3 (1/5) | **A0** (5/5) | **A0** (5/5) |
| IKE (0%) | Ostrożny | **A3** (5/5) | **A3** (4/5), A2 (1/5) | **A3** (3/5), A2 (1/5), A0 (1/5) |
| IKE (0%) | Zrównoważony | **A3** (4/5), A0 (1/5) | **A3** (3/5), A0 (2/5) | **A0** (3/5), A2 (1/5), A3 (1/5) |
| IKE (0%) | Nastawiony na zysk | **A0** (5/5) | **A0** (5/5) | **A0** (5/5) |

## Wnioski (do raportu Z2 i prezentacji Z3)

1. **Uzasadnienie domyślnego progu $\delta = 5$ p.p. w regule A2 (przy ograniczeniu rozdzielczości 500 ścieżek).** Próg `3 p.p.` jest jednoznacznie zbyt ciasny dla danych miesięcznych: wywołuje średnio `1,26` rebalansingu rocznie (częściej niż kalendarzowe A1), generuje najwyższy podatek (`19 332 PLN`) oraz najniższe K1 (`646 522 PLN`) i przegrywa z A1 w **5/5** ziaren w każdym z 3 profili na obu typach kont (**30/30** przypadków). Próg `10 p.p.` jest zbyt szeroki (`0,17` rebalansingu/rok): w **5/5** ziaren dopuszcza średni dryf K3 wyższy niż pasywne kierowanie dopłat A3 (`4,70` wobec `4,24 p.p.` na koncie zwykłym; w 2/5 ziaren jest przez A3 w pełni zdominowany w sensie Pareto). Wartość `5 p.p.` stanowi uzasadniony punkt kompromisu: utrzymuje dryf na poziomie zbliżonym do A1 (`2,51` wobec `2,39 p.p.`) przy o ok. `41%` rzadszym rebalansingu (`0,59` zdarzenia/rok). Jednocześnie mediany K1 dla A1 (`651 406 PLN`) i A2 ($\delta = 5$ p.p., `654 141 PLN`) różnią się o zaledwie `0,4%`, a K2 o `0,02 p.p.`, więc w profilach `cautious` i `balanced` kolejność A1 względem A2 ($\delta = 5$ p.p.) mieści się w szumie Monte Carlo 500 ścieżek (A2 przed A1 w `2/5` ziaren na koncie zwykłym i `2/5–3/5` na IKE; jedynie w `growth` A2 wyprzedza A1 w `5/5` ziaren na koncie zwykłym i `4/5` na IKE).
2. **Koszt rebalansingu ze sprzedażą wynika z podatku i utraconej premii za akcje, a nie z prowizji.** W 15-letnim horyzoncie na koncie zwykłym (średnia z 5 ziaren) coroczny rebalansing A1 obniża medianę K1 o `38 217 PLN` względem A0 (`0,52 p.p.` CAGR rocznie) i o `13 292 PLN` względem A3. Z tego `15 039 PLN` to podatek zapłacony przed likwidacją (tracący dalsze składanie procentu), podczas gdy dodatkowe prowizje względem A0 wynoszą średnio tylko `772 PLN`. Całkowite zniesienie prowizji (`0,29% -> 0%`) na koncie zwykłym nie zmienia zwycięzcy w żadnym z **15/15** przypadków (5 ziaren $\times$ 3 profile).
3. **Konto IKE podnosi wartość końcową netto wszystkich reguł o `91–97 tys. PLN`, ale nie zmienia głównego układu zwycięzców.** W profilu `cautious` na obu typach kont (z prowizją) wygrywa `A3` w **5/5** ziaren, w `balanced` `A3` wygrywa w **4/5** ziaren (`A0` w `1/5`), a w `growth` liderem jest `A0` — już na koncie zwykłym w **4/5** ziaren i na IKE w **5/5** ziaren (przejście na IKE przełącza lidera w `growth` z `A3` na `A0` wyłącznie na nietypowym `seed = 42`). Również zrównanie się `A2` i `A3` w `cautious` na IKE (`0,7477` vs `0,7478`) i jedyne zwycięstwo `A2` na IKE bez prowizji (`1/5` ziaren) występują tylko dla `seed = 42` — w pozostałych 4/5 ziaren `A3` utrzymuje wyraźną przewagę.
4. **Wysoka odporność lokalna na wagi AHP ($\pm$10%), przy wrażliwości min-max na wąski rozstęp K2 między ziarnami MC.** Na koncie zwykłym zaburzenia wag AHP o $\pm$10% zmieniają zwycięzcę tylko w **1/120** przypadków (5 ziaren $\times$ 3 profile $\times$ 8 zaburzeń), a na IKE w **5/120** (z czego 4 pochodzą wyłącznie z remisu `A2`/`A3` w `cautious` na `seed = 42`; w pozostałych 4 ziarnach w `cautious` na IKE jest `0/32` zmian). Porządek K1, K3 i K4 jest identyczny we wszystkich **5/5** ziaren, ale rozstęp mediany K2 między A0–A3 wynosi zaledwie `0,42–0,66 p.p.` — normalizacja min-max rozciąga tę drobną różnicę na pełną skalę `0–1`, co w pojedynczych ziarnach potrafi przełączyć 1. miejsce między `A0` i `A3` (np. `seed = 42` w `growth`, `seed = 2026` w `balanced`). Jest to istotne ograniczenie normalizacji min-max do omówienia w raporcie.
5. **Definicja K4 z karty premiuje A3 przy regularnych dopłatach, a po jej złagodzeniu zyskuje głównie A0, nie A2.** Ponieważ w A0–A2 comiesięczna dopłata `1 000 PLN` jest dzielona na trzy klasy aktywów, K4 z karty wynosi ok. `20,4–20,9` transakcji/rok wobec `12,1` w A3. Po zastąpieniu K4 liczbą transakcji rebalansujących (`rebalancing_only`: `A0 = 0`, `A3 = 0`) `A3` nadal wygrywa `cautious` w **5/5** ziaren na koncie zwykłym (`4/5` na IKE) i `balanced` w **3/5** ziaren na obu kontach, a `A0` wygrywa `growth` w **5/5** ziaren (zyskując brak kary w K4 względem `card`, choć już w `card` `A0` wygrywało `growth` w `4/5` ziaren na zwykłym i `5/5` na IKE). W wariancie `active_decisions` (`A0 = 0`, `A2 = 1,74`, `A3 = 11,93`) najbardziej zyskuje `A0`, przejmując 1. miejsce w `balanced` w **3/5** ziaren na obu kontach; `A3` nadal wygrywa `cautious` w **4/5** ziaren na koncie zwykłym i **3/5** na IKE, natomiast awans `A2` na 1. miejsce na IKE występuje tylko w **1/5** ziaren (`seed = 42`).

## Poprawki po review (PR #11)

| Uwaga | Poprawka |
|---|---|
| H1. Analizy $\delta$, kosztów/podatku, AHP i K4 były uruchamiane tylko dla jednego ziarna (`seed = 42`), przez co wnioski uogólniały nietypowy układ ziarna 42 | Dodany moduł `src/swd/calibration/robustness.py` powtarzający wszystkie analizy na wszystkich 5 ziarnach `CALIBRATION_SEEDS`, CLI zapisuje tabele per-seed (`seed` jako pierwsza kolumna) oraz 5 tabel zliczających `robustness_*.csv`, wykresy pokazują średnie z 5 ziaren, a sekcje wyników i wniosków przepisane z podaniem liczby ziaren `k/5` |

## Wykorzystanie GenAI i weryfikacja

- **Do czego użyto GenAI:** zaprojektowanie struktury podpakietu `src/swd/calibration/` (analogicznie do `swd.validation`), implementacja proxy `RecordedRule` zliczającego transakcje w miesiącach pełnego rebalansingu bez naruszania kontraktu `PortfolioSimulator`, budowa funkcji analizy wrażliwości (`delta.py`, `sensitivity.py`, `robustness.py`), wykresów w stylu raportu (`plots.py`) i CLI `swd-calibrate`, a także napisanie testów jednostkowych w `tests/calibration/`.
- **Jak zweryfikowano poprawność:**
  - test zgodności `evaluate_rule` z produkcyjnym `swd.pipeline.run_variant` (identyczne tabele `VariantSummary` i wektory kryteriów `K1-K4` co do bita),
  - testy własności domenowych: monotoniczność liczby rebalansingów i dryfu K3 względem $\delta$, zachowanie proporcji pozostałych wag i sumy równej 1 w `perturb_weight`, zerowe podatki i prowizje w wariancie `ike_zero_commission`, suma wkładów kryteriów równa `score` w analizie K4, zgodność `run_seeds` z pojedynczym przebiegiem i zliczania `winner_counts`/`ahead_counts`/`ahp_winner_changes`,
  - weryfikacja wszystkich wniosków bezpośrednio na tabelach `robustness_*.csv` z 5 niezależnych ziaren Monte Carlo oraz kontrola powtarzalności `uv run swd-calibrate`.

## Podkroki i commity

Każdy commit po sprawdzeniu `ruff check`, `ruff format --check` i `pytest`.

| Commit | Ścieżki |
|---|---|
| `add calibration and sensitivity plan` | `notes/implementation/10-calibration-sensitivity.md`, `notes/implementation-roadmap.md`, `notes/implementation/08-integration.md` |
| `implement calibration and sensitivity module` | `src/swd/calibration/`, `src/swd/locales/pl.toml`, `src/swd/locales/en.toml`, `pyproject.toml`, `tests/calibration/` |
| `generate calibration outputs and conclusions` | `data/results/calibration/`, `README.md` |
| `mark calibration and sensitivity in review` | `notes/implementation-roadmap.md`, `notes/dependency-graph.md`, `notes/implementation/10-calibration-sensitivity.md` |
| `run calibration analyses across all seeds` | `src/swd/calibration/`, `tests/calibration/`, `data/results/calibration/`, `notes/implementation/10-calibration-sensitivity.md`, `README.md` |

## Pliki

- `src/swd/calibration/trades.py`: `RecordedRule`, `RuleEvaluation`, `evaluate_rule`, `evaluate_rules`, trzy definicje K4 (`K4_MODES`),
- `src/swd/calibration/delta.py`: `CALIBRATION_DELTAS`, `DELTA_GRID`, `DeltaCalibrationResult`, `calibrate_delta`,
- `src/swd/calibration/sensitivity.py`: `COST_TAX_CASES`, `AHP_FACTORS`, `CALIBRATION_SEEDS`, `costs_tax_sensitivity`, `ahp_sensitivity`, `seed_sensitivity`, `k4_sensitivity`, `perturb_weight`,
- `src/swd/calibration/robustness.py`: `SeedRun`, `run_seed`, `run_seeds`, `stack`, `winner_counts`, `ahead_counts`, `ahp_winner_changes`, `seed_mean`,
- `src/swd/calibration/plots.py`: wykresy `delta_figure`, `costs_tax_figure`, `ahp_figure`, `k4_figure` (szerokość 15 cm, Latin Modern Roman 9 pt, PNG i PDF, średnie po 5 ziarnach),
- `src/swd/calibration/cli.py`, `pyproject.toml`: polecenie `swd-calibrate` (`--data-dir`, `--out-dir`, `--paths`, `--seeds`, `--workers`),
- `src/swd/locales/pl.toml`, `src/swd/locales/en.toml`: etykiety wykresów w sekcji `[calibration]`,
- `tests/calibration/`: 22 testy jednostkowe, wieloziarnowe, wykresów (PL/EN) i CLI,
- `data/results/calibration/`: 12 tabel CSV (7 tabel per-seed i 5 tabel `robustness_*.csv`) oraz 4 wykresy w formatach PNG i PDF,
- `README.md`: dokumentacja `uv run swd-calibrate` i układu katalogów.
