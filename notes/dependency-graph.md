# Graf zależności kroków

Zależności między krokami z `notes/implementation-roadmap.md`. Krawędź od kroku A do kroku B oznacza, że B wymaga wyników lub kodu z A. Zaślepki z kroku 02 pozwalają zacząć kroki 05, 06 i 07 przed końcem kroku 04, dlatego graf nie ma zależności miękkich.

## Diagram

```mermaid
flowchart TD
    subgraph E0["Etap 0 - przygotowanie"]
        S00["<s>00. Szkielet repozytorium<br/>AG</s>"]
    end
    subgraph E1["Etap 1 - karta problemu"]
        S01{{"<s>01. Karta Z1<br/>MF</s>"}}
    end
    subgraph E2["Etap 2 - implementacja"]
        S02["<s>02. Repo i interfejsy<br/>AG</s>"]
        S03["<s>03. Pobranie danych<br/>AG</s>"]
        S04["<s>04. Silnik A0-A3<br/>MK</s>"]
        S05["<s>05. Monte Carlo i K1-K4<br/>MF</s>"]
        S06["<s>06. AHP i ranking<br/>MF</s>"]
        S07["<s>07. Streamlit<br/>MF</s>"]
        S08{{"<s>08. Integracja - prototyp działa<br/>MF</s>"}}
        S09["<s>09. Walidacja i scenariusze<br/>AG</s>"]
        S10["<s>10. Kalibracja i wnioski<br/>MK</s>"]
    end
    subgraph E2R["Etap 2 - raport"]
        S11{{"<s>11. Raport Z2<br/>AG</s>"}}
    end
    subgraph E3["Etap 3 - prezentacja"]
        S12{{"<s>12. Prezentacja ok. 8 min<br/>MK</s>"}}
    end
    subgraph E4["Dokumentacja repozytorium"]
        S13["<s>13. README projektu<br/>AG</s>"]
    end

    S00 --> S01
    S00 --> S02
    S01 & S02 --> S03
    S02 & S03 --> S04
    S02 & S03 --> S05
    S02 --> S06
    S02 & S06 --> S07
    S04 & S05 & S07 --> S08
    S04 & S05 --> S09
    S08 & S09 --> S10
    S08 & S09 & S10 --> S11
    S11 --> S12
    S08 & S09 & S10 --> S13

    classDef ag fill:#dbeafe,stroke:#2563eb,color:#000
    classDef mk fill:#dcfce7,stroke:#16a34a,color:#000
    classDef mf fill:#fef3c7,stroke:#d97706,color:#000
    classDef done fill:#e5e7eb,stroke:#9ca3af,color:#6b7280,text-decoration:line-through
    class S00,S02,S03,S09,S11,S13 ag
    class S04,S10,S12 mk
    class S01,S05,S06,S07,S08 mf
    class S00,S01,S02,S03,S04,S05,S06,S07,S08,S09,S10,S11,S12,S13 done
```

## Legenda i oznaczanie wykonanych kroków

- Kolor węzła: osoba odpowiedzialna. Niebieski: AG (Adam Grącikowski), zielony: MK (Mikołaj Karbowski), żółty: MF (Marcin Falkowski).
- Sześciokąt: kamień milowy (karta Z1, prototyp działa, raport Z2, prezentacja).
- Szary, przekreślony węzeł: krok wykonany. Oznaczenie nakłada się po zakończeniu kroku, razem z utworzeniem PR (status `in review` w roadmapie), czyli przed mergem.
- Oznaczenie kroku jako wykonanego wymaga dwóch zmian, bo nie każdy renderer Mermaid stosuje `text-decoration` z `classDef`:
  - etykieta węzła w znaczniku `<s>`, np. `S00["<s>00. Szkielet repozytorium<br/>AG</s>"]`,
  - identyfikator węzła dopisany do linii `class ... done` na końcu diagramu (dodać ją, jeśli jeszcze jej nie ma, zawsze po liniach z kolorami osób, żeby je nadpisała), np. `class S00,S02 done`.
- W tabeli zależności nazwa wykonanego kroku jest przekreślona w Markdown, np. `~~00. Szkielet repozytorium~~`.

## Tabela zależności

| Krok | Osoba | Zależy od | Odblokowuje | Równolegle z |
|---|---|---|---|---|
| ~~00. Szkielet repozytorium~~ | AG | brak | 01, 02 | brak |
| ~~01. Karta problemu Z1~~ | MF | 00 | 03 | 02, 06, 07 |
| ~~02. Repozytorium i interfejsy~~ | AG | 00 | 03, 04, 05, 06, 07 | 01 |
| ~~03. Pobranie danych~~ | AG | 01, 02 | 04, 05 | 06, 07 |
| ~~04. Silnik symulacji A0-A3~~ | MK | 02, 03 | 08, 09 | 05, 06, 07 |
| ~~05. Monte Carlo i wskaźniki K1-K4~~ | MF | 02, 03 | 08, 09 | 04 |
| ~~06. AHP i ranking~~ | MF | 02 | 07 | 01, 03, 04 |
| ~~07. Aplikacja Streamlit~~ | MF | 02, 06 | 08 | 01, 03, 04 |
| ~~08. Integracja, prototyp działa~~ | MF | 04, 05, 07 | 10, 11, 13 | 09 |
| ~~09. Walidacja silnika i scenariusze historyczne~~ | AG | 04, 05 | 10, 11, 13 | 08 |
| ~~10. Kalibracja, wrażliwość i wnioski~~ | MK | 08, 09 | 11, 13 | brak |
| ~~11. Raport Z2~~ | AG | 08, 09, 10 | 12 | brak |
| ~~12. Prezentacja (ok. 8 min)~~ | MK | 11 | brak | brak |
| ~~13. README projektu~~ | AG | 08, 09, 10 | brak | 11, 12 |

## Ścieżka krytyczna

- **Najdłuższy łańcuch (szacunki czasu z roadmapy):** 00, 01, 03, 04, 09, 10, 11, 12, razem ok. 21-29 h pracy. Krok 01 (2-3 h) jest dłuższy niż równoległy krok 02 (1-2 h), więc to karta, a nie interfejsy, decyduje o starcie kroku 03. Krok 09 (2 h) i krok 08 (1-2 h) prowadzą równolegle do kroku 10, dłuższy jest zwykle krok 09.
- **Krok 04 (MK, 5-7 h)** to najdłuższy krok implementacyjny i blokuje zarówno integrację (08), jak i walidację (09). Każde jego opóźnienie przesuwa raport i prezentację.
- **Dokumenty na końcu ścieżki:** raport (11) czeka na kalibrację (10), a prezentacja (12) na raport, więc kroki 10, 11 i 12 nie mają zapasu.

## Grupy prac równoległych

- **Po kroku 00:** karta (01, MF) i interfejsy (02, AG) są niezależne.
- **Po kroku 02:** MF może zacząć AHP (06) i aplikację (07) na zaślepkach jeszcze przed danymi (03).
- **Po kroku 03:** silnik (04, MK) i Monte Carlo ze wskaźnikami (05, MF) powstają równolegle, Monte Carlo testowane na zaślepce `simulate`.
- **Po krokach 04 i 05:** integracja (08, MF) i walidacja (09, AG) idą równolegle.
- **AG między krokami 03 i 09:** brak zadań z grafu, czas na szkic rozdziałów raportu o metodach i narzędziach (dobór narzędzi, architektura, BPMN z kroku 01).

## Ryzyka dla grafu

- **Obciążenie MF:** kroki 01, 06, 07, 05 i 08 to ok. 9-14 h wykonywanych po kolei przez jedną osobę. Jeśli MF nie zdąży z aplikacją (07) przed końcem kroku 04, integracja (08) czeka na MF, a nie na silnik.
- **Zmiana interfejsów z kroku 02:** zmiana formatu `simulate` lub `metrics` po starcie kroków 04-07 wymaga poprawek w kilku modułach naraz. Dlatego sygnatury są zatwierdzane na spotkaniu zespołu w kroku 02.
- **Błędy znalezione w walidacji (09):** poprawki wracają do kroku 04 (MK) i mogą unieważnić wyniki już policzone w kroku 10, dlatego kalibracja zaczyna się dopiero po walidacji.
