# Krok 00. Szkielet repozytorium

Status: zmergowany (PR #1, merge `a704d2f`). Commity: `298ff02 add project skeleton`, `01ac63a add implementation roadmap`. Branch `feature/project-skeleton` z `origin/main` (`0d158e3`, initial commit z `README.md`).

## Context

W `main` jest tylko `README.md`. Struktura katalogów, szablony dokumentów i plan pracy zespołu istniały lokalnie poza repozytorium. Krok wprowadza je do repozytorium, żeby każda osoba pracowała na tej samej strukturze i widziała swoje kroki. Kroki 01-12 roadmapy to ustalony w zespole podział pracy, z osobami oznaczonymi skrótami AG, MK i MF.

## Decyzje (uzgodnione)

| Temat | Decyzja |
|---|---|
| Podział pracy | dwa branche: najpierw szkielet (ten krok), po merge'u karta Z1 (krok 01, `docs/problem-card`) |
| Numeracja kroków | 00 szkielet, 01-12 według kolejności wykonywania |
| Osoby | AG = Osoba 1, MK = Osoba 2, MF = Osoba 3 (mapowanie z karty Z1) |
| Terminy | bez dat w roadmapie, tylko kolejność i kamienie milowe |
| Podsumowania kroków | w plikach `notes/implementation/NN-<slug>.md`, nie w `README.md` |
| Materiały źródłowe | karta w wersji roboczej (PDF i `.tex`), krótki opis i dotychczasowy plan zadań zostają nieśledzone i są usuwane po zakończeniu kroku 01 |
| Zależności | tylko twarde, bez zależności miękkich (zaślepki z kroku 02 je zastępują) |

## Zakres

- `.gitignore` (lokalne `CLAUDE.md` i `.claude/`), `data/.gitkeep`, `src/.gitkeep`, `notes/implementation/.gitkeep`,
- `docs/`: szablony `project-overview/` (Z1), `project-report/` (Z2), `project-presentation/` (Z3), skrypty `docs/scripts/build-tex.ps1` i `build-tex.sh`, `university-logo.png`. Szablony Z2 i Z3 oraz pliki `.bib` są na razie puste,
- `notes/implementation-roadmap.md`: zespół, tabela statusu, kamienie milowe, zasady przekrojowe, opis kroków 00-12,
- `notes/dependency-graph.md`: diagram Mermaid z kolorami osób, legenda oznaczania wykonanych kroków, tabela zależności, ścieżka krytyczna, prace równoległe, ryzyka.

Poza zakresem: kod Pythona i zależności (krok 02), treść karty (krok 01).

## Commity

| Commit | Ścieżki | Poza commitem |
|---|---|---|
| `add project skeleton` | `.gitignore`, `data/.gitkeep`, `src/.gitkeep`, `docs/` (bez ignorowanego `docs/CLAUDE.md`), `notes/implementation/.gitkeep` | `CLAUDE.md`, `.claude/`, materiały źródłowe w `notes/` |
| `add implementation roadmap` | `notes/implementation-roadmap.md`, `notes/dependency-graph.md`, `notes/implementation/00-project-skeleton.md` | jw. |

## Wykonanie

- Szacunki czasu kroków i ścieżka krytyczna policzone z czasów kroków w roadmapie: łańcuch 00, 01, 03, 04, 09, 10, 11, 12 daje ok. 21-29 h. Karta (01, 2-3 h) jest dłuższa niż równoległe interfejsy (02, 1-2 h), więc leży na ścieżce krytycznej.
- Obciążenie MF: kroki 01, 06, 07, 05 i 08 po kolei, ok. 9-14 h (ryzyko w grafie zależności).
