# Krok 04. Silnik symulacji A0-A3

Status: w trakcie realizacji. Branch `feature/simulation-engine` z `origin/main` (merge PR #7: `dfd9dfa`).

## Zakres

Zastąpienie zaślepek reguł A1-A3 pełną implementacją oraz dodanie właściwego symulatora portfela zgodnego z kontraktami z kroku 02:

- `src/swd/rules.py`: implementacja reguł `Calendar` (A1), `Threshold` (A2) i `CashFlow` (A3), walidacja `delta` w `Threshold`,
- `src/swd/simulate.py`: nowa klasa `PortfolioSimulator` realizująca `Simulator` (`Protocol`) z prowizjami, progiem kwoty minimalnej (`min_trade`), gotówką (`cash`), podatkiem 19% (0% dla IKE) liczonym metodą średniej ceny zakupu oraz wartością netto po podatku przy likwidacji (`net_value`). `StubSimulator` pozostaje bez zmian do kroku 08,
- `src/swd/__init__.py`: eksport `PortfolioSimulator`,
- `tests/test_rules.py`, `tests/test_simulate.py`: testy jednostkowe reguł i symulatora, w tym weryfikacja przykładu z karty Z1.

## Decyzje

| Temat | Decyzja |
|---|---|
| Klasa symulatora | `PortfolioSimulator` w `src/swd/simulate.py`, eksportowana w `swd`. `StubSimulator` zostaje do kroku 08 (`feature/integration`) |
| Reguła A1 (`Calendar`) | W miesiącu startowym (`values.sum() == 0`) i w miesiącach innych niż styczeń inwestuje `cash` według wag docelowych bez sprzedaży; w styczniu przywraca wagi docelowe (`_to_target`) |
| Reguła A2 (`Threshold`) | W miesiącu startowym inwestuje według wag docelowych; w kolejnych miesiącach przywraca wagi docelowe, gdy `max(abs(w - w*)) > delta`, w przeciwnym razie inwestuje `cash` według wag docelowych bez sprzedaży |
| Reguła A3 (`CashFlow`) | W miesiącu startowym inwestuje według wag docelowych; w kolejnych miesiącach bez sprzedaży, cała gotówka `cash` trafia do najbardziej niedoważonej klasy (`argmax(w* - w)`) |
| Stan portfela | Tablice `(values, cost_basis)` oraz skalar `cash` — przy średniej cenie zakupu matematycznie równoważne śledzeniu `(units, price, cost_basis)`, bez dzielenia przez ceny |
| Baza podatkowa | `cost_basis` bez doliczania prowizji maklerskich; podatek `tax_rate * max(S - C_sold, 0)` bez kompensacji strat (dokładna zgodność z przykładem z karty Z1: `161,50 PLN`) |
| Brak dźwigni (`cash >= 0`) | Sprzedaże realizowane przed zakupami, prowizja i podatek pomniejszają wpływ ze sprzedaży; przy niedoborze gotówki na zakupy i ich prowizje budżet brutto `g_j` skalowany proporcjonalnie tak, aby `invested_j + commission(invested_j) = g_j` |
| Wartość netto (`net_value`) | `value - tax_rate * sum(max(V_j - C_j, 0))` (podatek przy likwidacji per klasa, bez prowizji likwidacyjnej, dzięki czemu dla `tax_rate = 0` zachodzi `net_value == value`) |
| Próg `min_trade` | Transakcje o wartości bezwzględnej poniżej `min_trade` są pomijane; niezainwestowana kwota zostaje w nieoprocentowanej gotówce (`cash`) |

## Uproszczenia

- średnia cena zakupu zamiast kolejki FIFO (zgodnie z kartą Z1),
- podatek pobierany przy każdej sprzedaży z zyskiem bez rocznego rozliczania strat,
- prowizje maklerskie nie powiększają kosztu uzyskania przychodu i nie pomniejszają zysku podatkowego,
- gotówka czekająca na przekroczenie `min_trade` nie jest oprocentowana,
- przy domyślnych parametrach (`monthly_contribution = 1000`, `min_trade = 500`, wagi `60/30/10`) w A0 części dopłat przypadające na obligacje i złoto pozostają poniżej progu `500 PLN` (gotówka zbiega asymptotycznie do `1666,67 PLN`), co jest bezpośrednim skutkiem reguły podziału dopłaty i progu minimalnego — w A3 cała dopłata trafia do jednej klasy i omija ten problem,
- ułamkowe udziały ETF (brak zaokrąglania do całych sztuk).

## Podkroki i commity

Każdy commit poprzedzony sprawdzeniem `uv run ruff check`, `uv run ruff format --check` i `uv run pytest`.

| Commit | Ścieżki |
|---|---|
| `add simulation engine plan` | `notes/implementation/04-simulation-engine.md`, `notes/implementation-roadmap.md` |
| `implement rebalancing rules A1-A3` | `src/swd/rules.py`, `tests/test_rules.py` |
| `implement portfolio simulator` | `src/swd/simulate.py`, `src/swd/__init__.py`, `tests/test_simulate.py` |
| `mark simulation engine in review` | `notes/implementation-roadmap.md`, `notes/dependency-graph.md`, `notes/implementation/04-simulation-engine.md` |

## Wykonanie

Liczby robocze (dane `data/returns.csv`, 264 miesiące, domyślne `Params`, 500 ścieżek po 180 miesięcy, `PortfolioSimulator` + `Evaluator`):

| Wariant | K1 p50 [PLN] | K2 p50 | K3 średnia | K4 średnia [szt./rok] | Podatek p50 [PLN] | Prowizje p50 [PLN] |
|---|---:|---:|---:|---:|---:|---:|
| A0 (`BuyAndHold`) | 706 473 | 0,2271 | 0,1807 | 12,13 | 0 | 1 184 |
| A1 (`Calendar`) | 637 308 | 0,2089 | 0,0273 | 13,90 | 16 546 | 2 188 |
| A2 (`Threshold`, $\delta=5$ p.p.) | 635 327 | 0,2079 | 0,0261 | 13,64 | 17 805 | 2 279 |
| A3 (`CashFlow`) | 657 803 | 0,2053 | 0,0434 | 12,13 | 0 | 1 184 |

- czas pełnego przebiegu 500 ścieżek $\times$ 4 reguły + ocena `Evaluator`: ok. 17,6 s (lokalnie, Windows),
- przykład z karty Z1 (100 000 PLN, 60/30/10, po roku hossy +20% / 0% / −5%): A1 daje dokładnie `161,50 PLN` podatku i `29,42 PLN` prowizji („około 30 PLN”), A0/A2/A3 bez transakcji rebalansujących.

## Pliki

- `src/swd/rules.py`: pełna implementacja `Calendar` (A1), `Threshold` (A2) z walidacją `delta`, `CashFlow` (A3),
- `src/swd/simulate.py`: klasa `PortfolioSimulator` implementująca `Simulator`, z obsługą prowizji (procent i minimum), progu `min_trade`, gotówki `cash`, podatku 19%/0% od średniej ceny zakupu oraz `net_value` po podatku przy likwidacji,
- `src/swd/__init__.py`: eksport `PortfolioSimulator`,
- `tests/test_rules.py`: testy jednostkowe reguł A0-A3 (styczeń vs pozostałe miesiące, próg $\delta$ i granica, najbardziej niedoważona klasa, suma transakcji = `cash`),
- `tests/test_simulate.py`: testy jednostkowe `PortfolioSimulator` (kontrakt, przykład z karty Z1, A0 bez kosztów = wzór analityczny, zgodność z `StubSimulator` przy zerowych kosztach, IKE `net_value == value`, sprzedaż ze stratą bez podatku, podatek likwidacyjny, akumulacja `cash` poniżej `min_trade`, prowizja minimalna i procentowa, przypadek zerowego kapitału, test dymny na `data/returns.csv`).
