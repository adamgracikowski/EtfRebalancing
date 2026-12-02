# Krok 01. Karta problemu Z1

Status: w realizacji. Branch `docs/problem-card` z `origin/main` (merge PR #1: `a704d2f`).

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

(uzupełniane po każdym rozdziale)
