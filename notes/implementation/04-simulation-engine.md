# Krok 04. Silnik symulacji A0-A3

Status: zmergowany (PR #8, merge `c844f38`). Branch `feature/simulation-engine` z `origin/main` (merge PR #7: `dfd9dfa`). Commity: `59a7128 add simulation engine plan`, `d9403bc implement rebalancing rules A1-A3`, `bf7d321 implement portfolio simulator`.

## Zakres

Zastąpienie zaślepek reguł A1-A3 pełną implementacją oraz dodanie właściwego symulatora portfela zgodnego z kontraktami z kroku 02:

- `src/swd/rules.py`: implementacja reguł `Calendar` (A1), `Threshold` (A2) i `CashFlow` (A3), walidacja `delta` w `Threshold`, metoda pomocnicza `rebalances`,
- `src/swd/simulate.py`: nowa klasa `PortfolioSimulator` realizująca `Simulator` (`Protocol`) z prowizjami, progiem kwoty minimalnej (`min_trade`), gotówką wolną i przypisaną do klas (`earmarked`), podatkiem 19% (0% dla IKE) liczonym metodą średniej ceny zakupu oraz wartością netto po podatku przy likwidacji (`net_value`). `StubSimulator` pozostaje bez zmian do kroku 08,
- `src/swd/__init__.py`: eksport `PortfolioSimulator`,
- `tests/test_rules.py`, `tests/test_simulate.py`: testy jednostkowe reguł i symulatora, w tym weryfikacja przykładu z karty Z1 oraz akumulacji kwot poniżej `min_trade` per klasa aktywów.

## Decyzje

| Temat | Decyzja |
|---|---|
| Klasa symulatora | `PortfolioSimulator` w `src/swd/simulate.py`, eksportowana w `swd`. `StubSimulator` zostaje do kroku 08 (`feature/integration`) |
| Reguła A1 (`Calendar`) | W miesiącu startowym (`values.sum() == 0`) i w miesiącach innych niż styczeń inwestuje nową gotówkę według wag docelowych bez sprzedaży; w styczniu przywraca wagi docelowe (`_to_target`) |
| Reguła A2 (`Threshold`) | W miesiącu startowym inwestuje według wag docelowych; w kolejnych miesiącach przywraca wagi docelowe, gdy `max(abs(w - w*)) > delta`, w przeciwnym razie inwestuje nową gotówkę według wag docelowych bez sprzedaży |
| Reguła A3 (`CashFlow`) | W miesiącu startowym inwestuje według wag docelowych; w kolejnych miesiącach bez sprzedaży, cała nowa gotówka trafia do najbardziej niedoważonej klasy (`argmax(w* - w)`) |
| Stan portfela | Tablice `(values, cost_basis, earmarked)` oraz skalar `cash` — przy średniej cenie zakupu śledzenie `(values, cost_basis)` jest równoważne `(units, price, cost_basis)`, bez dzielenia przez ceny |
| Baza podatkowa | `cost_basis` bez doliczania prowizji maklerskich; podatek `tax_rate * max(S - C_sold, 0)` bez kompensacji strat (dokładna zgodność z przykładem z karty Z1: `161,50 PLN`) |
| Brak dźwigni (`cash >= 0`) | Sprzedaże realizowane przed zakupami, prowizja i podatek pomniejszają wpływ ze sprzedaży; budżet brutto `gross_j` każdej klasy mieści się w dostępnej gotówce i pokrywa kwotę zakupu oraz prowizję (`invested_j + commission(invested_j) = gross_j`) |
| Wartość netto (`net_value`) | `value - tax_rate * sum(max(V_j - C_j, 0))` (podatek przy likwidacji per klasa, bez prowizji likwidacyjnej, dzięki czemu dla `tax_rate = 0` zachodzi `net_value == value`) |
| Próg `min_trade` i `earmarked` | Pominięte zakupy poniżej `min_trade` zostają przypisane do danej klasy (`earmarked[j]`) i w kolejnych miesiącach powiększają zamierzony zakup tej klasy aż do przekroczenia `min_trade` (w kolumnie `cash` raportowana jest suma gotówki wolnej i `earmarked`). W miesiącach pełnego rebalansingu (`_to_target`) `earmarked` wraca do wspólnej puli, bo `_to_target` uwzględnia już całą gotówkę i niedobory klas |

## Uproszczenia

- średnia cena zakupu zamiast kolejki FIFO (zgodnie z kartą Z1),
- podatek pobierany przy każdej sprzedaży z zyskiem bez rocznego rozliczania strat,
- prowizje maklerskie nie powiększają kosztu uzyskania przychodu i nie pomniejszają zysku podatkowego,
- gotówka czekająca na przekroczenie `min_trade` nie jest oprocentowana,
- ułamkowe udziały ETF (brak zaokrąglania do całych sztuk).

## Podkroki i commity

Każdy commit poprzedzony sprawdzeniem `uv run ruff check`, `uv run ruff format --check` i `uv run pytest`.

| Commit | Ścieżki |
|---|---|
| `add simulation engine plan` | `notes/implementation/04-simulation-engine.md`, `notes/implementation-roadmap.md` |
| `implement rebalancing rules A1-A3` | `src/swd/rules.py`, `tests/test_rules.py` |
| `implement portfolio simulator` | `src/swd/simulate.py`, `src/swd/__init__.py`, `tests/test_simulate.py` |
| `fix earmarked cash for skipped purchases` | `src/swd/rules.py`, `src/swd/simulate.py`, `tests/test_rules.py`, `tests/test_simulate.py`, `notes/implementation/04-simulation-engine.md` |
| `mark simulation engine in review` | `notes/implementation-roadmap.md`, `notes/dependency-graph.md`, `notes/implementation/04-simulation-engine.md` |

## Wykonanie

Liczby robocze (dane `data/returns.csv`, 264 miesiące, domyślne `Params`, 500 ścieżek po 180 miesięcy, `PortfolioSimulator` + `Evaluator`):

| Wariant | K1 p50 [PLN] | K2 p50 | K3 średnia | K4 średnia [szt./rok] | Podatek p50 [PLN] | Prowizje p50 [PLN] |
|---|---:|---:|---:|---:|---:|---:|
| A0 (`BuyAndHold`) | 681 286 | 0,2095 | 0,0980 | 20,40 | 0 | 1 804 |
| A1 (`Calendar`) | 636 955 | 0,2078 | 0,0239 | 20,90 | 14 833 | 2 560 |
| A2 (`Threshold`, $\delta=5$ p.p.) | 637 866 | 0,2065 | 0,0251 | 20,80 | 15 586 | 2 648 |
| A3 (`CashFlow`) | 657 803 | 0,2053 | 0,0434 | 12,13 | 0 | 1 184 |

- czas pełnego przebiegu 500 ścieżek $\times$ 4 reguły + ocena `Evaluator`: ok. 20,9 s (lokalnie, Windows),
- przykład z karty Z1 (100 000 PLN, 60/30/10, po roku hossy +20% / 0% / −5%): A1 daje dokładnie `161,50 PLN` podatku i `29,42 PLN` prowizji („około 30 PLN”), A0/A2/A3 bez transakcji rebalansujących,
- przy domyślnych parametrach (`1 000 PLN`/mies., `60/30/10`, `min_trade = 500 PLN`) w A0 akcje (`600 PLN`) dokupowane są co miesiąc, obligacje (`300 PLN`/mies.) co 2 miesiące, a złoto (`100 PLN`/mies.) co 5 miesięcy.

## Poprawki po review

| Uwaga | Poprawka |
|---|---|
| H1. Przy domyślnych parametrach części dopłat poniżej `min_trade` wracały do wspólnej puli i w 60% trafiały do akcji zamiast akumulować się na obligacje i złoto | Wektor `earmarked` w `PortfolioSimulator` przechowuje pominięte kwoty zakupów osobno dla każdej klasy i dolicza je do zakupów tej samej klasy w kolejnych miesiącach; w miesiącach pełnego rebalansingu (`rebalances`) `earmarked` jest łączone ze wspólną pulą i zerowane |

## Pliki

- `src/swd/rules.py`: pełna implementacja `Calendar` (A1), `Threshold` (A2) z walidacją `delta`, `CashFlow` (A3) oraz metoda `rebalances`,
- `src/swd/simulate.py`: klasa `PortfolioSimulator` implementująca `Simulator`, z obsługą prowizji (procent i minimum), progu `min_trade` i gotówki przypisanej per klasa (`earmarked`), podatku 19%/0% od średniej ceny zakupu oraz `net_value` po podatku przy likwidacji,
- `src/swd/__init__.py`: eksport `PortfolioSimulator`,
- `tests/test_rules.py`: testy jednostkowe reguł A0-A3 (styczeń vs pozostałe miesiące, próg $\delta$ i granica, najbardziej niedoważona klasa, suma transakcji = `cash`, flaga `rebalances`),
- `tests/test_simulate.py`: testy jednostkowe `PortfolioSimulator` (kontrakt, przykład z karty Z1, A0 bez kosztów = wzór analityczny, zgodność z `StubSimulator` przy zerowych kosztach, IKE `net_value == value`, sprzedaż ze stratą bez podatku, podatek likwidacyjny, akumulacja `earmarked` per klasa dla domyślnych `Params` i czyszczenie przy rebalansingu, prowizja minimalna i procentowa, przypadek zerowego kapitału, test dymny na `data/returns.csv`).
