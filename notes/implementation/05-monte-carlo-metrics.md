# Krok 05. Monte Carlo i wskaźniki K1-K4

Status: zmergowany (PR #6, squash `ee7000f`). Commity: `616680b add monte carlo metrics plan`, `d861f8b implement block bootstrap`, `a158498 implement criteria metrics`, `9d9bec2 mark monte carlo metrics in review`, `78f6a1b fix monte carlo review findings`. Branch `feature/monte-carlo-metrics` z `origin/main` (merge PR #5: `66ce5aa`).

## Zakres

Zaślepki `MonteCarlo` i `Evaluator` z kroku 02 zastąpione prawdziwą implementacją:

- `src/swd/montecarlo.py` (`MonteCarlo`): bootstrap blokowy krawędziowy (ang. *moving block bootstrap*, Kunsch 1989). Ścieżka to sklejone bloki po 12 kolejnych miesięcy historii, początek bloku losowany ze zwracaniem spośród wszystkich $T - b + 1$ możliwych, wynik przycięty do 180 miesięcy. Kopiowane są całe wiersze historii, więc zostaje zależność między sąsiednimi miesiącami i między klasami aktywów. Nowa metoda `sample_indices` zwraca numery miesięcy historii użytych w ścieżkach (do testów i kroku 09),
- `src/swd/metrics.py` (`Evaluator`): K1-K4, CAGR i wskaźnik Sharpe'a, sumy podatków i prowizji, metody pomocnicze `contributions`, `period_returns`, `unit_value`, `max_drawdown`, `mean_drift`, `cagr`, `sharpe` oraz funkcja `irr`,
- `src/swd/model.py`: `Params.risk_free_rate` domyślnie 0,035.

`VariantResult` (percentyle 10, 50, 90 i średnia po ścieżkach, `criteria()` dla rankingu) został w kroku 02 i nie wymagał zmian.

Wzory:

- stopa miesięczna bez wpływu dopłat (ang. *time-weighted*): $r_t = \frac{V_t}{V_{t-1} + c_t} - 1$, gdzie $V_t$ to wartość portfela (ETF i gotówka) na koniec miesiąca $t$, $c_t$ dopłata na początku miesiąca $t$ (w pierwszym miesiącu kapitał początkowy), $V_{-1} = 0$,
- wartość jednostki: $U_t = \prod_{s \le t} (1 + r_s)$, $U_{-1} = 1$,
- K1: $V^{netto}_T$, ostatnia wartość netto (po podatku przy likwidacji),
- K2: $\max_t \left(1 - \frac{U_t}{\max_{s \le t} U_s}\right)$, wzór z karty Z1 zastosowany do wartości jednostki, szczyt obejmuje wartość startową 1,
- K3: średnia po miesiącach z $\max_j |w_{j,t} - w^*_j|$, wagi ETF na koniec miesiąca bez gotówki,
- K4: liczba transakcji podzielona przez długość historii w latach,
- CAGR: $(1 + r)^{12} - 1$, gdzie $r$ to miesięczna IRR: $V^{netto}_T = \sum_t c_t (1 + r)^{T - t}$, rozwiązanie metodą bisekcji (jedyne, bo prawa strona rośnie z $r$),
- Sharpe: $\sqrt{12} \cdot \frac{\overline{r - r_f}}{s(r - r_f)}$, $r_f = (1 + 0{,}035)^{1/12} - 1$, $s$ to odchylenie z próby.

## Decyzje

| Temat | Decyzja |
|---|---|
| K2 | obsunięcie wartości jednostki (stopy bez wpływu dopłat), a nie salda konta: dopłaty nie maskują spadków, K2 nie zależy od wielkości dopłat ani momentu w horyzoncie |
| CAGR | IRR netto: kapitał początkowy, dopłaty i końcowa wartość netto, więc obejmuje podatki, prowizje i podatek przy likwidacji |
| Stopa wolna od ryzyka | 3,5% rocznie: średnia stopa referencyjna NBP ważona czasem w okresie danych (3,45%, wyliczenie niżej) zaokrąglona do 0,5 p.p., zwykły parametr `Params.risk_free_rate` |
| Limit MDD inwestora | dotyczy tej samej wielkości co K2, czyli wartości jednostki. Etykieta suwaka w aplikacji to "Limit obsunięcia wartości jednostki [%]", raport opisze to jako odstępstwo od karty Z1 (zakres kroku 11) |
| Bootstrap | krawędziowy (ang. *moving block*), jak w cytowanej w karcie pracy Kunscha, bez zawijania historii w pętlę |
| Brakujące wartości | Sharpe to NaN przy mniej niż 2 stopach lub stałych stopach, CAGR to NaN, gdy nic nie wpłacono lub wartość końcowa nie jest skończona (błąd symulatora nie udaje całkowitej straty), i -1, gdy wartość końcowa nie jest dodatnia. Miesiąc bez niczego zainwestowanego ma dryf równy największej wadze docelowej |

## Uproszczenia

- bloki krawędziowe: miesiące z pierwszych i ostatnich 11 miesięcy historii trafiają do ścieżek rzadziej niż pozostałe,
- ścieżki łączą bloki z różnych okresów, więc na styku bloków nie ma ciągłości poziomu cen (ścieżka składa się ze stóp zwrotu, nie z cen),
- stopa wolna od ryzyka stała w całym horyzoncie,
- K2 i Sharpe liczone z wartości brutto (bez podatku przy likwidacji), podatek i prowizje obniżają wartość dopiero przy transakcji.

## Stopa wolna od ryzyka

- źródło: archiwum podstawowych stóp procentowych NBP, `https://static.nbp.pl/dane/stopy/stopy_procentowe_archiwum.xml` (pozycja `ref`, ostatnia zmiana w pliku: 3,75% od 2026-03-05, pobrane 2026-12-03),
- metoda: stopa obowiązująca w każdym dniu od 2004-12-01 do 2026-11-30 (te same 264 miesiące co `data/returns.csv`), średnia arytmetyczna po dniach,
- wynik: 3,45% (średnia ze średnich miesięcznych też 3,45%, średnia geometryczna 3,44%), zakres od 0,10% (2020-2021) do 6,75% (2022-2023),
- średnie roczne [%]: 2005 5,34, 2006 4,06, 2007 4,41, 2008 5,72, 2009 3,77, 2010 3,50, 2011 4,22, 2012 4,61, 2013 2,94, 2014 2,38, 2015 1,59, 2016-2019 1,50, 2020 0,50, 2021 0,34, 2022 5,28, 2023 6,45, 2024 5,75, 2025 5,10, 2026 (do listopada) 3,80.

## Podkroki i commity

Każdy commit po `ruff check`, `ruff format --check` i `pytest` (przez `uv run`) i po approve. Poza commitami: `CLAUDE.md`, `.claude/`, raporty z review w `notes/`.

| Commit | Ścieżki |
|---|---|
| `add monte carlo metrics plan` | `notes/implementation/05-monte-carlo-metrics.md`, `notes/implementation-roadmap.md` (kroki 03 i 06 `merged`, krok 05 `in progress`, zakres kroku 05), `notes/implementation/06-ahp-ranking.md` (status) |
| `implement block bootstrap` | `src/swd/montecarlo.py`, `tests/test_montecarlo.py` |
| `implement criteria metrics` | `src/swd/metrics.py`, `src/swd/model.py`, `tests/test_metrics.py` |
| `mark monte carlo metrics in review` (po push i PR) | roadmapa (`in review`, PR), plan (status, commity), `notes/dependency-graph.md` (S05 `done`) |
| `fix monte carlo review findings` | `src/swd/metrics.py`, `tests/test_metrics.py`, `src/swd/model.py`, `src/swd/locales/pl.toml`, `src/swd/locales/en.toml`, `notes/implementation-roadmap.md` (zakres kroku 11), plan |

## Wykonanie

Liczby robocze (dane `data/returns.csv`, 264 miesiące, domyślne `Params`, 500 ścieżek po 180 miesięcy, `StubSimulator` bez kosztów, więc tylko orientacyjnie do czasu kroku 04):

| Wariant | K1 p50 [PLN] | K2 p10 / p50 / p90 | K3 średnia | CAGR p50 | Sharpe p50 |
|---|---|---|---|---|---|
| A0 | 781101 | 0,094 / 0,209 / 0,308 | 0,098 | 0,096 | 0,61 |
| A1 (zaślepka: rebalansing co miesiąc) | 727119 | 0,087 / 0,207 / 0,302 | 0,009 | 0,090 | 0,58 |

- portfel 60/30/10 z miesięcznym rebalansingiem na samej historii: średnioroczna stopa 0,0916, maksymalne obsunięcie 0,3051,
- czas: losowanie 500 ścieżek ok. 0,06 s, symulacja i ocena 2 wariantów ok. 9 s (zaślepka symulatora).
- poprawki po review PR #6: bisekcja w `irr` kończy się, gdy przedział przestaje się zmniejszać (ok. 60 zamiast 200 kroków, `irr` dla 180 miesięcy ok. 0,4 ms zamiast ok. 1,5 ms), NaN dla nieskończonej wartości końcowej, wyliczenie stopy wolnej od ryzyka z danych NBP, etykieta limitu MDD.

## Pliki

- `src/swd/montecarlo.py`: bootstrap blokowy, `sample_indices`,
- `src/swd/metrics.py`: `Evaluator` (K1-K4, CAGR, Sharpe), `irr`,
- `src/swd/model.py`: domyślna stopa wolna od ryzyka i jej źródło w docstringu,
- `src/swd/locales/pl.toml`, `src/swd/locales/en.toml`: etykieta limitu obsunięcia wartości jednostki,
- `tests/test_montecarlo.py`: kształt i zakres indeksów, ciągłość bloków, osiągalność każdego początku bloku, blok równy historii, kopiowanie całych wierszy i korelacji, powtarzalność,
- `tests/test_metrics.py`: stopy bez dopłat, K2 na przykładzie, w którym saldo spada o 1,8%, a jednostka o 10%, K2 zgodne ze wzorem karty bez dopłat, K3, IRR na znanej stopie, IRR dla wartości końcowej NaN i nieskończonej, CAGR z wartości netto, Sharpe z $r_f$ i bez, stopy z symulacji portfela o stałych wagach równe ważonym stopom klas,
- `notes/implementation-roadmap.md`: statusy kroków 03, 05 i 06, zakres kroków 05 i 11,
- `notes/implementation/06-ahp-ranking.md`: status po merge'u.
