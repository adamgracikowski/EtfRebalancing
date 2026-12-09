# Krok 12. Prezentacja (Z3) i scenariusz demo na żywo

## Zakres i decyzje

- **Plik źródłowy:** `docs/project-presentation/project-presentation.tex` (11 slajdów w `docs/project-presentation/slides/`).
- **Wynikowy PDF:** `docs/project-presentation/project-presentation.pdf` (kompilowany poleceniem `powershell -ExecutionPolicy Bypass -File docs\scripts\build-tex.ps1 docs\project-presentation\project-presentation.tex`).
- **Styl:** nowoczesny, minimalistyczny motyw Beamer 16:9 (`aspectratio=169`, `9pt`), logo Politechniki Warszawskiej (Wydział MiNI) na slajdzie tytułowym, spójna paleta kolorów z wykresami z raportu (granat, morski, bursztyn, koral, niebieski).
- **Brak zrzutów ekranu aplikacji:** zamiast statycznych zrzutów przygotowano dedykowany slajd *Demo na żywo* (slajd 6) z podsumowaniem scenariusza i tabelami referencyjnymi (jako punkt odniesienia i plan B) oraz poniższą instrukcję wyklikania demo w uruchomionej aplikacji Streamlit.
- **Spójność danych:** wszystkie liczby i wykresy (wektorowe PDF z `data/results/validation/` i `data/results/calibration/`) pochodzą bezpośrednio z wyjść skryptów `swd-validate` i `swd-calibrate` oraz z raportu Z2 (`docs/project-report/`).

---

## Przygotowanie przed wystąpieniem (checklista)

1. Uruchomić aplikację lokalnie przed zajęciami:
   ```powershell
   uv run streamlit run app.py
   ```
2. Otworzyć w przeglądarce `http://localhost:8501/?lang=pl` w trybie pełnego okna (powiększenie 90–100%, żeby wykresy i panel boczny były dobrze czytelne na rzutniku).
3. Wykonać jedno próbne kliknięcie **Przelicz** dla parametrów domyślnych (konto zwykłe) oraz raz dla **IKE (podatek 0%)** i wrócić do **Zwykłe (podatek 19%)**. Dzięki `st.cache_data` oba zestawy będą już rozgrzane (ewentualnie zrestartować przed demo, jeśli chcemy pokazać rzeczywisty czas ~4–5 s).
4. Otworzyć `docs/project-presentation/project-presentation.pdf` w trybie pełnoekranowym obok przeglądarki (`Alt+Tab` na slajdzie 6).

---

## Scenariusz demo na żywo (ok. 2–2,5 min, po slajdzie 6)

### Krok 1: Przypadek bazowy (konto zwykłe, profil zrównoważony) [~45 s]

1. Po otwarciu `http://localhost:8501/?lang=pl` symulacja uruchamia się automatycznie dla domyślnych parametrów w panelu bocznym (**Parametry symulacji**):
   - *Kapitał początkowy:* `100 000`, *Miesięczna dopłata:* `1 000`, *Horyzont [lata]:* `15`,
   - *Wagi docelowe [%]:* `Akcje = 60`, `Obligacje = 30`, `Złoto = 10`,
   - *Typ konta:* **Zwykłe (podatek 19%)**, *Próg A2 [p.p.]:* `5`,
   - *Koszty transakcji* (zwinięty expander): *Prowizja:* `0,29%`, *Minimalna prowizja:* `5,00 PLN`, *Minimalna kwota transakcji:* `500 PLN`.
2. **Ważne:** aplikacja otwiera się na zakładce **Preferencje** z domyślnie wybranym pierwszym profilem **Ostrożny** (`0,842`). Żeby uzyskać przypadek bazowy ze slajdu 6:
   - w polu *Profil inwestora* przełącz z **Ostrożny** na **Zrównoważony** (wynik w zielonym banerze na górze od razu zmieni się na **A3. Dopłatami, wynik 0,764 z 1**),
   - pod suwakami w sekcji *Limit ryzyka* widać już domyślnie zaznaczony **Ustaw limit obsunięcia** = `25%`.
3. Przejdź do zakładki **Ranking**:
   - pokaż tabelę rankingu (A3: `0,764`, A2: `0,442`, A0: `0,357`, A1: `0,333`) oraz wykres **Wkład kryteriów do wyniku** (A3 wygrywa w K2 i K4 i dobrze trzyma wagi: `4,3 p.p.` vs `9,8 p.p.` w A0).
4. Przejdź do zakładki **Wyniki**:
   - pokaż wykres **Wartość netto portfela: mediana i pasmo 10-90 percentyla** (kliknij w legendzie `A3`, żeby ją wyróżnić), zwracając uwagę na szeroki rozrzut p10–p90 (`474–949 tys. PLN`) wobec małych różnic między regułami,
   - w tabeli wskaż podatek (A1 i A2 ok. `15 tys. PLN`, A0 i A3 `0 PLN`).

### Krok 2: Zmiana preferencji i test spójności AHP [~45 s]

1. Wróć do zakładki **Preferencje**.
2. W polu *Profil inwestora* przełącz z **Zrównoważony** na **Nastawiony na zysk**. Zielony baner na górze odświeży się **natychmiast** bez ponownego liczenia Monte Carlo (A3: `0,655`, A0: `0,605`).
3. W polu *Sposób podania preferencji* przełącz z **Gotowy profil** na **Własne porównania parami**:
   - przesuń **tylko jeden suwak**, drugi od góry (`K1. Wartość końcowa netto czy K3. Zgodność z profilem ryzyka?`), z `K1 5x ważniejsze` w prawo na **`K3 5x ważniejsze`** (ponieważ `K1 > K2` 4x i `K2 > K3` 2x, powstaje sprzeczny cykl),
   - po prawej pojawi się żółte ostrzeżenie **Porównania niespójne: CR = ... (wymagane poniżej 0,10)** z dokładną sugestią poprawy porównania `K1` i `K3`.
4. Przełącz z powrotem *Sposób podania preferencji* na **Gotowy profil** (zostaje wybrany **Nastawiony na zysk**).

### Krok 3: Analiza „co jeśli”, konto IKE (podatek 0%) [~30 s]

1. W panelu bocznym zmień *Typ konta* na **IKE (podatek 0%)** i kliknij czerwony/główny przycisk **Przelicz**.
2. Zwróć uwagę na dwa efekty:
   - w zielonym banerze na górze (przy wciąż wybranym profilu **Nastawiony na zysk**) liderem staje się **A0. Brak rebalansingu**, wynik **0,605 z 1** (A3 spada na `0,558`),
   - w zakładce **Wyniki** mediana K1 wszystkich reguł skacze o **89–95 tys. PLN** (A0: `681 -> 776 tys.`, A3: `658 -> 747 tys.`), a suma podatków spada do `0 PLN`.
3. Opcjonalnie (jeśli zostanie 15 s): w zakładce **Preferencje** przełącz profil na **Ostrożny** (nadal na IKE) i pokaż niemal idealny remis **A3 (`0,748`)** vs **A2 (`0,748`)**.
4. `Alt+Tab` z powrotem do slajdu 7 (**Zachowanie reguł w kryzysach historycznych**).

---

## Plan czasowy wystąpienia (~8–9 minut)

| Slajd | Tytuł | Czas | Kluczowy przekaz |
|---|---|---:|---|
| 1 | Slajd tytułowy | 0:15 | Przedstawienie zespołu i tematu |
| 2 | Problem decyzyjny i decydent | 0:45 | Portfel ETF, 3 trudności decyzji, podział pracy SWD vs człowiek |
| 3 | Warianty A0–A3 i kryteria K1–K4 | 0:45 | 4 reguły (konto jako parametr), 4 kryteria + agregacja po ścieżkach |
| 4 | Dobór metod | 0:50 | Symulacja + MC (block bootstrap) + AHP, dlaczego nie optymalizacja i ML |
| 5 | Architektura systemu | 0:40 | 4 warstwy, kontrakty `Protocol`, brak sieci w aplikacji, jeden silnik |
| 6 | **Demo na żywo** | **2:15** | Slajd wprowadzający (15 s) + 3 kroki w Streamlit (2:00) |
| 7 | Kryzysy historyczne | 0:40 | 2008, 2020, 2022: małe różnice K2, wpływ USD/PLN, dryf A0 |
| 8 | Kalibracja progu $\delta$ | 0:45 | Dlaczego $\delta = 5$ p.p. (3 p.p. za ciasny, 10 p.p. gorszy od A3) |
| 9 | Analiza wrażliwości (5 ziaren) | 0:45 | Podatek > prowizje, stabilność IKE, odporność AHP (1/120), definicja K4 |
| 10 | Ograniczenia i niepewność | 0:35 | Średnia cena vs FIFO, min-max dla K2, K4 a dopłaty, 500 ścieżek |
| 11 | Podsumowanie i wnioski | 0:30 | A3 przy dopłatach, A0 dla zysku, koszt podatku, zaproszenie do pytań |
| **Razem** | **11 slajdów + demo** | **~8:35** | Łatwo zmieścić w równych 8:00 (demo ~1:45) |

---

## Wykorzystanie GenAI i weryfikacja

- **Do czego użyto GenAI:** zaprojektowanie nowoczesnego minimalistycznego szablonu Beamer 16:9 w LaTeX, podział treści na 12 modularnych plików w `docs/project-presentation/slides/`, dostosowanie diagramu architektury TikZ do proporcji 16:9 oraz opracowanie scenariusza demo na żywo i planu czasowego.
- **Jak zweryfikowano:** kompilacja `docs/scripts/build-tex.ps1` bez błędów i niezdefiniowanych odwołań, wizualna kontrola wszystkich 12 wyrenderowanych stron PDF pod kątem przepełnień tekstu, tabel i wykresów, a także zgodność liczb z raportem Z2 (`docs/project-report/`) oraz plikami wynikowymi `data/results/`.
