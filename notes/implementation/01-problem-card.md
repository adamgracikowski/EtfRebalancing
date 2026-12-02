# Krok 01. Karta problemu Z1

Status: w review (PR #2). Commity: `facc404 add problem card decision section`, `adc4090 add problem card justification section`, `183cefa add problem card alternatives and criteria sections`, `b28bd90 add problem card data section`, `78f9303 add problem card solution section`, `aa7e8e1 add problem card prototype section`. PDF karty commituje osobno MF. Branch `docs/problem-card` z `origin/main` (merge PR #1: `a704d2f`).

## Context

Karta problemu decyzyjnego (Zadanie 1) istnieje w wersji roboczej jako osobny dokument LaTeX z własną preambułą (`xltabular`, ramka "W skrócie"). Krok przenosi ją do szablonu `docs/project-overview/` z podziałem na rozdziały i dostosowuje do zasad pisania z lokalnego `docs/CLAUDE.md`, bez zmian merytorycznych. Autor treści: MF, skład w szablonie: AG.

## Decyzje (uzgodnione)

| Temat | Decyzja |
|---|---|
| Struktura | 7 rozdziałów jak w karcie: decyzja i decydent, uzasadnienie, warianty, kryteria i preferencje, dane i niepewność, szkic rozwiązania, założenia prototypu |
| Pliki | `docs/project-overview/sections/NN-<nazwa>.tex`, `\input` w `project-overview.tex` |
| Strona tytułowa | zespół: Adam Grącikowski, Mikołaj Karbowski, Marcin Falkowski |
| Ramka "W skrócie" | bez ramki, treść w zdaniach otwierających rozdział 1 |
| Odwołanie do ZEFIR | zostaje |
| Tabele | `table[H]` z `tabularx`, podpis i etykieta `tab:`, przywołane w tekście |
| Diagram architektury | TikZ w `figure[H]` w `\ifrysunki ... \fi` |
| Bibliografia | karty 4 funduszy (`@online`) oraz źródła definicji: AHP i CR, bootstrap blokowy, wskaźnik Sharpe'a |
| Commity | rozdział po rozdziale, pierwszy razem z preambułą i bibliografią, każdy po approve |

## Liczby (skrypt w scratchpadzie)

Przykład z karty (portfel 100000 PLN, 60/30/10, akcje +20%, obligacje 0%, złoto -5%, prowizja 0,29%, minimum 5 PLN):

- po roku: 72000, 30000, 9500 PLN, razem 111500 PLN, wagi 64,574%, 26,906%, 8,520%,
- dryf (maksymalne odchylenie wagi): 4,574 p.p. (akcje), w karcie 4,6 p.p.,
- A1: sprzedaż akcji za 5100 PLN, zakup obligacji za 3450 PLN i złota za 1650 PLN,
- koszt nabycia sprzedanych akcji 4250 PLN, zysk 850 PLN, podatek 161,50 PLN,
- prowizje: 14,79 + 10,01 + 5,00 (minimum, bo 4,79 jest poniżej 5) = 29,80 PLN, w karcie "około 30 PLN".

Przykład korzyści (różnica 0,3 p.p. rocznie, 100000 PLN, 15 lat): różnica wartości końcowej zależy od stopy bazowej: 4% daje 7637 PLN, 5% 8734 PLN, 6% 9975 PLN, 7% 11378 PLN, 8% 12963 PLN. "Około 10000 PLN" odpowiada stopie około 6% rocznie, więc to założenie dopisano do zdania w karcie.

## Wykonanie

- Rozdziały 1-7 w `docs/project-overview/sections/` (`01-decision` do `07-prototype`). PDF: 10 stron (strona tytułowa, spis treści, 7 stron treści, bibliografia), 7 tabel, 1 rysunek, 2 wzory, 7 pozycji bibliografii.
- Ramka "W skrócie" stała się akapitem po zdaniu otwierającym rozdział 1. Zdanie otwierające rozdział 1 wskazuje pozostałe rozdziały, zdania otwierające rozdziały 2, 4, 5 i 7 wskazują swoje podrozdziały, więc każda etykieta ma odwołanie.
- Odstępstwa od karty roboczej (bez zmian merytorycznych):
  - zakres danych "około 21 lat" zmieniony na "około 22 lat" (od przełomu 2004 i 2005 r. do grudnia 2026 r.),
  - w przykładzie korzyści dopisane założenie stopy zwrotu około 6% rocznie (patrz Liczby),
  - "maksymalne obsunięcie" w ograniczeniach (rozdział 1) opisane słowami, wzór dopiero w rozdziale 4,
  - definicje dopisane przy pierwszym użyciu: CR, wskaźnik Sharpe'a, CAGR, bootstrap blokowy, percentyl, FIFO, robo-doradca, zaślepki,
  - "z backtestu" zastąpione przez "na danych historycznych" (bez dodatkowego terminu angielskiego),
  - rola "Decydent (faktycznie podejmuje decyzję)" skrócona do "Decydent", bo mówi to zdanie przed tabelą.
- Kontrole: build bez `Overfull`, `undefined` i błędów cytowań, brak średników poza kodem TikZ i listą `\qtylist`, każda etykieta przywołana.
- Wąska kolumna "Kod" w tabelach 2 i 3 dawała przepełnienie wiersza (0,6 i 2,1 pt), poszerzona.
- Poprawki po review:
  - kwota minimalna transakcji (rozdział 1): dopłata lub jej część poniżej 500 PLN czeka jako gotówka, bo bez tego A0 i A3 przy typowych dopłatach łamałyby ograniczenie,
  - agregacja po ścieżkach ujednolicona: w rankingu mediana dla K1 i K2, średnia dla K3 i K4, percentyle 10, 50 i 90 informacyjnie, ostrzeżenie przy medianie MDD powyżej limitu,
  - A2 w tabeli wariantów: po przekroczeniu progu powrót do wag docelowych,
  - przykład A3: w roku bez dopłat brak transakcji,
  - skład: tabela kryteriów za wzorami (bez pustej przestrzeni na stronie 4), szersza kolumna w tabeli podziału pracy, strona tytułowa bez kotwicy hyperref (zdublowana kotwica `page.1`).
- BPMN: nie dołączony do karty, przechodzi do raportu (krok 11), o ile prowadzący nie wymaga go w Z1.
