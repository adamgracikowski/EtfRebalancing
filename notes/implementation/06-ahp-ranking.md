# Krok 06. AHP i ranking

Status: w review (PR #4). Commity: `f91185d add ahp ranking plan`, `7d717cb implement ahp and ranker`. Branch `feature/ahp-ranking` z `origin/main` (merge PR #3: `5d548fa`).

## Zakres

Zaślepki `Ahp` i `Ranker` z kroku 02 zastąpione prawdziwą implementacją w `src/swd/ahp.py`:

- `Ahp`: wagi kryteriów K1-K4 metodą wektora własnego z macierzy porównań parami w skali Saaty'ego, wskaźnik niespójności CI i współczynnik spójności CR, macierz sprawdzana przy tworzeniu (kształt 4 x 4, dodatnie wartości, jedynki na przekątnej, odwrotna symetria, skala 1/9-9),
- `Ahp.from_comparisons`: macierz z 6 porównań parami (dla formularza w kroku 07), kolejność par w `PAIRS`,
- 3 gotowe profile inwestora (ostrożny, zrównoważony, nastawiony na zysk) zapisane jako 6 porównań,
- `Ranker`: normalizacja min-max K1-K4 do 0-1 (1 to najlepsza wartość, kryteria minimalizowane odwrotnie), suma ważona, ranking, flaga przekroczenia limitu MDD.

Wzory:

- wagi: wektor własny $w$ dla największej wartości własnej $\lambda_{max}$ macierzy $A$, znormalizowany do sumy 1,
- $CI = (\lambda_{max} - n) / (n - 1)$, $CR = CI / RI_n$, dla $n = 4$: $RI_4 = 0{,}90$ (tablica Saaty'ego),
- porównania uznane za spójne, gdy $CR < 0{,}10$,
- normalizacja: $(x - min) / (max - min)$ dla K1, $(max - x) / (max - min)$ dla K2-K4.

## Decyzje

| Temat | Decyzja |
|---|---|
| Profile | uzgodnione porównania (tabela niżej), wszystkie z $CR < 0{,}02$ |
| Porównania parami | `Ahp.from_comparisons` z 6 wartości, kolejność (K1, K2), (K1, K3), (K1, K4), (K2, K3), (K2, K4), (K3, K4) |
| Test referencyjny | niezależne wyliczenie: macierz spójna z znanych wag (wynik dokładnie te wagi, $CR = 0$) oraz macierz niespójna porównana z metodą potęgową i wzorem na CR |
| Kryterium stałe | gdy wszystkie warianty mają tę samą wartość kryterium, każdy dostaje 1, kryterium nie zmienia kolejności |
| Remisy | równe wyniki dostają ten sam numer w rankingu (`rank(method="min")`) |
| Limit MDD | tylko ostrzeżenie (`mdd_breach`), nie zmienia wyniku ani pozycji, zgodnie z kartą Z1 |

Profile (porównania i wynikowe wagi K1, K2, K3, K4):

| Profil | K1/K2 | K1/K3 | K1/K4 | K2/K3 | K2/K4 | K3/K4 | Wagi | CR |
|---|---|---|---|---|---|---|---|---|
| ostrożny | 1/3 | 1/2 | 2 | 2 | 4 | 3 | 0,160 0,467 0,277 0,095 | 0,011 |
| zrównoważony | 1 | 2 | 3 | 2 | 3 | 2 | 0,351 0,351 0,189 0,109 | 0,004 |
| nastawiony na zysk | 4 | 5 | 5 | 2 | 2 | 1 | 0,599 0,189 0,106 0,106 | 0,010 |

## Uproszczenia

- tablica $RI$ zapisana dla $n$ od 1 do 7, używana tylko dla $n = 4$,
- normalizacja min-max zależy od zbioru porównywanych wariantów: dodanie lub usunięcie wariantu może zmienić wyniki pozostałych (standardowa cecha tej metody).

## Pliki

- `src/swd/ahp.py`: `Ahp` (wektor własny, CI, CR, walidacja macierzy, `from_comparisons`), `comparison_matrix`, `PAIRS`, `PROFILE_COMPARISONS`, `PROFILES`, `RANDOM_INDEX`, `Ranker` (`normalize`, `rank`),
- `src/swd/__init__.py`: eksport `PAIRS` i `comparison_matrix`,
- `tests/test_ahp.py`: testy wag, CR, walidacji, profili, normalizacji, rankingu, remisów i flagi MDD,
- `tests/test_interfaces.py`: dane testu formatu `Ranker` bez remisu (zaślepka dawała zawsze różne pozycje),
- `notes/implementation-roadmap.md`: krok 02 `merged`, krok 06 `in review`,
- `notes/dependency-graph.md`: krok 06 oznaczony jako wykonany.
