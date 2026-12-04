# Krok 07. Aplikacja Streamlit

Status: w review (PR #7). Commity: `a6436c7 add streamlit app plan`, `701f4dc add ahp consistency hint`, `20db3b9 build streamlit app`, `7287ecf mark streamlit app in review`, `cf0abf4 address streamlit app review`. Branch `feature/streamlit-app` z `origin/main` (merge PR #6: `ee7000f`).

## Zakres

Zaślepkowa aplikacja z kroku 02 zastąpiona pełnym interfejsem inwestora od parametrów do rankingu (podrozdział o prototypie w karcie Z1). Do kroku 08 symulacja działa na `StubSimulator`.

- `app.py`: tylko układ widoków Streamlit, stan i cache,
- `src/swd/ui/`: czyste funkcje bez Streamlit (etykiety, format liczb, tabele do wyświetlenia, wykresy Altair, paleta), testowane w pytest,
- `src/swd/ahp.py`: skala Saaty'ego i wskazanie najbardziej niespójnego porównania (podpowiedź przy $CR \ge 0{,}10$),
- `src/swd/locales/pl.toml`, `en.toml`: nowe teksty.

```mermaid
flowchart LR
    F["Formularz parametrów<br/>przycisk Przelicz"] --> S["simulate_variant<br/>st.cache_data, osobno A0-A3"]
    S --> W["Wyniki: wykres, K1-K4, rozkłady"]
    P["Preferencje: profil albo 6 porównań"] --> R["Ranker"]
    L["Limit MDD<br/>w Preferencjach"] --> R
    S --> R
    R --> K["Ranking i rekomendacja"]
```

Preferencje i limit MDD działają od razu (są tanie), symulacja liczy się dopiero po przycisku.

## Układ aplikacji

Panel boczny:

- język (przełącznik Polski / English i `?lang=en`),
- formularz "Parametry symulacji" (`st.form`, przycisk "Przelicz"): kapitał, dopłata, horyzont 10-20 lat (karta Z1), wagi docelowe akcji, obligacji i złota (3 pola w %, suma musi wynosić 100), typ konta (zwykłe 19% albo IKE 0%), próg $\delta$ dla A2, w rozwijanej sekcji "Koszty transakcji": prowizja [%], minimalna prowizja [PLN], minimalna kwota transakcji [PLN],
- tylko pola, które wymagają przycisku "Przelicz".

Część główna:

- tytuł, informacja o zaślepkach, ostrzeżenie o danych syntetycznych (jak dotąd),
- rekomendacja: najlepszy wariant, jego wynik i ostrzeżenie, jeśli przekracza limit MDD,
- zakładki:
  - **Preferencje**, dwie kolumny. Z lewej wybór "gotowy profil" albo "własne porównania" i limit MDD (pole wyboru "Ustaw limit" i suwak 5-60%, limit w karcie jest opcjonalny). W trybie profilu 6 suwaków pokazuje porównania profilu jako nieaktywne. Własne: 6 suwaków (`select_slider`) w skali Saaty'ego od "Ki 9x ważniejsze" przez "równie ważne" do "Kj 9x ważniejsze", startowo ustawione na porównania wybranego profilu, osobny zestaw dla każdego profilu, zachowany przy zmianie trybu, profilu i języka. Z prawej wagi K1-K4 (wykres słupkowy) i CR z oceną spójności. Przy $CR \ge 0{,}10$ ostrzeżenie z najbardziej niespójną parą i sugerowaną wartością, ranking dalej liczony,
  - **Wyniki**: wykres wartości netto A0-A3 (mediana i pasmo 10-90 percentyla, oś X w latach od startu, przerywana linia sumy wpłat, kliknięcie w legendę wyróżnia wariant), tabela K1-K4 w jednostkach z karty (statystyki z `RANKING_STATISTICS`), w rozwijanej sekcji rozkład p10, p50, p90 i średnia dla K1-K4, CAGR, Sharpe'a, podatków i prowizji oraz opisy wariantów,
  - **Ranking**: tabela (miejsce, wariant, wynik, przekroczenie limitu MDD), wykres słupkowy skumulowany z wkładem kryteriów do wyniku (waga razy znormalizowana wartość), użyte wagi.

## Decyzje

| Temat | Decyzja |
|---|---|
| Wykresy | Altair (`st.altair_chart`), już instalowany razem ze Streamlit, dopisany jawnie przez `uv add altair`, bo `ui.py` go importuje |
| Przeliczanie | parametry symulacji w `st.form` z przyciskiem "Przelicz", pierwsze uruchomienie liczy wartości domyślne. Preferencje AHP i limit MDD przeliczają ranking od razu |
| $CR \ge 0{,}10$ | ostrzeżenie z wartością CR, najbardziej niespójną parą i sugestią, ranking liczony dalej |
| Struktura | `app.py` (widoki) i pakiet `src/swd/ui/` (czyste funkcje z testami w `tests/ui/`), AppTest tylko dla przepływu |
| Cache | `simulate_variant` w `st.cache_data` osobno dla każdej reguły zwraca tylko tabele zbiorcze (`summary()`, `value_bands()`), a nie 500 historii, żeby odczyt z cache był szybki. Limit MDD jest poza formularzem, więc nie wchodzi do klucza, a $\delta$ wchodzi tylko dla A2 |
| Podpowiedź CR | `Ahp.worst_pair()`: para z największym $|\ln(a_{ij} w_j / w_i)|$ i jej wartość spójna z wagami $w_i / w_j$, w aplikacji zaokrąglona do skali Saaty'ego |
| Wagi docelowe | 3 pola liczbowe w % (krok 5, dowolne liczby całkowite), suma różna od 100 daje błąd i wstrzymuje symulację. Sprawdza je tylko `Params`, aplikacja łapie `ValueError` |
| Układ strony | `layout="wide"`, żeby wykres wartości i tabele mieściły się bez przewijania w poziomie |
| Format liczb | w wersji PL spacja jako separator tysięcy i przecinek dziesiętny, w tabelach (`Styler`), komunikatach i na wykresach (wyrażenie Vega zamienia separatory) |
| Kolory | warianty A0-A3: pierwsze 4 kolory domyślnej palety kategorycznej, kryteria K1-K4: 4 inne kolory tej palety, suma wpłat szara. Obie czwórki sprawdzone walidatorem palety (rozróżnialność także przy zaburzeniach widzenia barw), przy słabszym kontraście z tłem wartości są podpisane albo dostępne w tabeli. Kolory wykresów w `Palette` (`src/swd/ui/theme.py`), kolor widżetów w `.streamlit/config.toml` (`primaryColor` = kolor A0) |

## Uproszczenia

- liczba ścieżek (500), długość bloku i ziarno stałe, niewidoczne w aplikacji,
- stopa wolna od ryzyka stała (3,5%), niewidoczna w aplikacji, bo służy tylko miernikowi informacyjnemu,
- do kroku 08 wyniki z zaślepki symulatora (bez podatku, prowizji i kwoty minimalnej), więc pola kosztów i typ konta nie zmieniają jeszcze wyników, a zaślepki A1-A3 dają te same wartości i dzielą 1. miejsce,
- rekomendacja pokazuje pierwszy wariant rankingu, przy remisie nie wymienia pozostałych,
- tooltip na wykresie wartości pokazuje jedną serię, najbliższą kursorowi,
- wykresy mają kolory dobrane do jasnego tła, w ciemnym motywie Streamlit są czytelne, ale bez osobnej palety.

## Poprawki po review (PR #7)

| Uwaga | Poprawka |
|---|---|
| M1. Własne porównania znikały po zmianie trybu lub profilu | stan suwaków przypisywany ponownie na początku każdego przebiegu (`keep_widget_state`), w trybie profilu suwaki widoczne jako nieaktywne |
| M2. Limit MDD pod przyciskiem "Przelicz" i poza ekranem | limit przeniesiony do zakładki Preferencje: w panelu bocznym tylko pola wymagające przycisku, w części głównej wszystko działa od razu |
| M3. `ui.py` z czterema odpowiedzialnościami | pakiet `src/swd/ui/`: `labels.py`, `formatting.py`, `tables.py`, `charts.py`, `theme.py`, testy w `tests/ui/`. Skala Saaty'ego, `nearest_saaty` i `saaty_towards` przeniesione do `ahp.py`, `Ahp.revision()` zwraca sugestię już na skali |
| L1. Kolory na sztywno, niezależne od motywu | `Palette` (frozen dataclass) przekazywana do wykresów, `.streamlit/config.toml` z `primaryColor` z palety, jedna paleta dla obu motywów |
| L2. Wybór języka z listy | `st.segmented_control` z nazwami "Polski" i "English", etykieta z `app.language` |
| L3. Krotki zamiast typów | `VariantSummary` (`rule`, `summary`, `value_bands`, `criteria()`) w `results.py` zamiast krotki w cache, `Measure` (`scale`, `decimals`) w `MEASURES` |
| L4. Podwójny nawias w rekomendacji | "Rekomendowany wariant: {rule}, wynik {score} z 1." |
| L5. Preferencje w jednej kolumnie | dwie kolumny: dane wejściowe z lewej, wagi i CR z prawej |
| L6. Wagi sprawdzane dwa razy | usunięte `ui.target_weights`, sprawdza tylko `Params` |
| L7. Importy z modułów | `PROFILE_COMPARISONS`, `SAATY_SCALE`, `nearest_saaty`, `saaty_towards`, `ranking_criteria`, `VariantSummary` eksportowane z `swd` |

Znalezione przy sprawdzaniu w przeglądarce: po zmianie języka radio (typ konta, tryb preferencji) i lista profili nie pokazywały wybranej opcji, a serwer mógł wrócić do wartości domyślnej. Streamlit 1.68 zapamiętuje etykietę wybranej opcji, a po zmianie języka etykieta nie pasuje do żadnej opcji. Poprawka: te same ponowne przypisanie stanu co w M1 wysyła wartość jeszcze raz z nowymi etykietami. AppTest tego nie wykrywa (sprawdza stan po stronie serwera), więc sprawdzone ręcznie.

## Podkroki i commity

Każdy commit po `ruff check`, `ruff format --check` i `pytest` (przez `uv run`) i po approve. Poza commitami: `CLAUDE.md`, `.claude/`, raporty z review w `notes/`.

| Commit | Ścieżki |
|---|---|
| `add streamlit app plan` | ten plik, `notes/implementation-roadmap.md` (krok 05 `merged`, krok 07 `in progress`), `notes/implementation/05-monte-carlo-metrics.md` (status) |
| `add ahp consistency hint` | `src/swd/ahp.py` (`worst_pair`), `tests/test_ahp.py` |
| `build streamlit app` | `src/swd/ui.py`, `tests/test_ui.py`, `app.py`, `src/swd/results.py` (`ranking_criteria`), `src/swd/locales/pl.toml`, `src/swd/locales/en.toml`, `tests/test_app.py`, `pyproject.toml`, `uv.lock` (altair), `README.md` (opis aplikacji) |
| `mark streamlit app in review` (po push i PR) | roadmapa (`in review`, PR), plan (status, commity), `notes/dependency-graph.md` (S07 `done`) |

## Testy i weryfikacja

- `tests/ui/` (`test_labels.py`, `test_formatting.py`, `test_tables.py`, `test_charts.py`, `test_theme.py`): etykiety w PL i EN, format liczb w PL i EN (także wyrażenia Vega), tabela K1-K4 i rozkłady w jednostkach z karty, tabela rankingu z kolumną limitu tylko przy limicie, wkłady kryteriów sumują się do wyniku z `Ranker`, dane wykresu wartości (lata, mediana, suma wpłat), poprawne specyfikacje wykresów, kolory z przekazanej palety, `primaryColor` zgodny z paletą,
- `tests/test_ahp.py`: skala Saaty'ego (malejąca, odwrotnie symetryczna), zaokrąglanie do skali i sugestia o co najmniej jeden krok, porównania profili leżą na skali, `revision` daje wartość ze skali w stronę wag, `worst_pair` wskazuje każde z 6 porównań zaburzonych 6-krotnie w obie strony w macierzy spójnej, sugestia leży między wartością zaburzoną a spójną i obniża CR, dla macierzy spójnej sugestia równa się porównaniu,
- `tests/test_app.py` (AppTest): przebieg w obu językach (zakładki, 3 tabele, rekomendacja, CR profilu), przełącznik języka zachowuje profil i tryb, tryb profilu pokazuje 6 nieaktywnych suwaków z porównaniami profilu, własne porównania przetrwają zmianę trybu i profilu, niespójne porównania dają ostrzeżenie i ranking, wyłączony limit MDD usuwa kolumnę przekroczenia, limit 5% daje ostrzeżenie przy rekomendacji, wagi o sumie innej niż 100 dają błąd bez symulacji,
- ręcznie w przeglądarce (`uv run streamlit run app.py`): cały przepływ w PL i EN, zrzuty ekranu do raportu (krok 11).

## Wykonanie

- testy: 182 (było 139), po poprawkach z review 188, `pytest` ok. 20 s. Pierwszy przebieg aplikacji w AppTest ok. 12 s, kolejne korzystają z cache i trwają poniżej 1 s,
- sprawdzone ręcznie w przeglądarce (okno 1400 x 900, motyw jasny i ciemny): zakładki, wyróżnianie wariantu w legendzie, tooltip, ostrzeżenie przy $CR \ge 0{,}10$ z podpowiedzią, błąd sumy wag, wersja EN. Poprawione przy tym: docstring aliasu typu wyświetlany przez "magic" Streamlit, ucięte etykiety osi i legendy, legenda bez linii, wykres wkładów ściśnięty (Streamlit mieści w zadanej wysokości także oś i legendę), czarne podpisy niewidoczne w ciemnym motywie, separatory liczb w PL,
- dodatki względem planu: `ranking_criteria` w `src/swd/results.py` (kryteria z tabeli zbiorczej, używane przez `VariantResult.criteria` i aplikację, bo cache nie przechowuje historii),
- funkcje `ui` i aplikacja w jednym commicie zamiast dwóch z planu: nowe teksty zastępują klucze starej aplikacji, a testy `ui` potrzebują nowych kluczy, więc osobno jeden z commitów nie przechodziłby testów,
- usunięte klucze tekstów: `app.parameters`, `app.preferences`, `param.ike` (zastąpione formularzem i polem typu konta),
- serwer Streamlit nie przeładowuje modułów z `src/swd` po zmianie, tylko `app.py`: po zmianie pakietu trzeba go uruchomić ponownie.

## Pliki

- `app.py`: przełącznik języka, formularz parametrów, zakładki Preferencje (z limitem MDD), Wyniki i Ranking, rekomendacja, cache tabel zbiorczych, zachowanie stanu widżetów,
- `src/swd/ui/` (nowy pakiet): `labels.py` (nazwy, `Measure`, etykiety skali Saaty'ego), `formatting.py` (format liczb w pandas i Vega), `tables.py`, `charts.py`, `theme.py` (`Palette`),
- `.streamlit/config.toml` (nowy): `primaryColor` widżetów,
- `src/swd/ahp.py`: skala Saaty'ego, `Ahp.worst_pair`, `Ahp.revision`,
- `src/swd/results.py`: `ranking_criteria`, `VariantSummary`, `VariantResult.aggregate`,
- `src/swd/__init__.py`, `src/swd/i18n.py` (`LANGUAGE_NAMES`): eksporty,
- `src/swd/locales/pl.toml`, `en.toml`: teksty formularza, preferencji, wykresów, rozkładów i rekomendacji,
- `tests/ui/` (nowy), `tests/test_ahp.py`, `tests/test_app.py`, `tests/test_interfaces.py`,
- `pyproject.toml`, `uv.lock`: altair,
- `README.md`: opis aplikacji.

## Gotowe, gdy

Cały przepływ (parametry, preferencje, wyniki, ranking) da się przejść w aplikacji na zaślepkach w obu językach, testy przechodzą.
