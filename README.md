# CineStream

Menedżer kolekcji filmowej, recenzji i premier platform VOD.

Autorzy: Mateusz Mazur, Jan Olejnik

Uruchomienie: `python src/main.py`

Testy odpalają się same na GitHubie na Linuksie, Windowsie i macOS:

| Gałąź | Status testów |
|---|---|
| `main` – wydanie | [![Testy main](https://github.com/JanOlejnik2006/pythonJOiMM/actions/workflows/testy.yml/badge.svg?branch=main)](https://github.com/JanOlejnik2006/pythonJOiMM/actions/workflows/testy.yml?query=branch%3Amain) |
| `develop` – bieżąca praca | [![Testy develop](https://github.com/JanOlejnik2006/pythonJOiMM/actions/workflows/testy.yml/badge.svg?branch=develop)](https://github.com/JanOlejnik2006/pythonJOiMM/actions/workflows/testy.yml?query=branch%3Adevelop) |

Testy (pytest, katalog `tests/`): najpierw raz `pip install pytest`, potem `python -m pytest -v`

Pomiary wydajności (przed i po optymalizacji): `python benchmark.py`


## Historia wersji

### 6.1.0 (2026-12-22)
- benchmark.py: pomiary przed i po optymalizacji na 5000 filmów, cProfile i EXPLAIN QUERY PLAN
- szybsze budowanie kolekcji: słownik ID w menedżerze zamiast przeglądania całej listy
- opcja „13. Szukaj po tagach” (gatunek, platforma, film/serial) przez indeks odwrócony
- indeksy SQLite na watchlist_id i rating, filtr oceny korzysta z indeksu
- testy równoważności wersji przed i po, benchmark odpalany też na GitHub Actions
- test przepełnienia kolejki potoku: 201. ocena rzuca queue.Full
- opcja „14. Sprawdź przepełnienie kolejki”: program sam sprawdza, czy pełna kolejka zgłasza błąd

### 6.0.1 (2026-12-22)
- większa kolejka potoku: limit 200 zamiast 20
- poprawiona łączna liczba commitów w sprawozdaniu

### 6.0.0 (2026-12-15)
- testy przeniesione do katalogu tests/ i przepisane na pytest (conftest.py, fikstury z tmp_path i yield, parametrize, pytest.raises, pytest.approx)
- średnia ważona ocen (czasem seansu) w watchliście, z testami parametryzowanymi
- izolacja zależności w testach: monkeypatch losowania w CatalogSyncWorker i MagicMock zamiast serwera
- opcja „12. Zasyp potok ocenami”: ustawiana liczba ocen i czas pracy konsumenta (test obciążenia)
- GitHub Actions odpala teraz python -m pytest -v na Linuksie, Windowsie i macOS

### 5.1.4 (2026-12-08) – hotfix
- czytelniejszy komunikat: „liczba elementów w kolejce: N” zamiast „w kolejce: N”

### 5.1.3 (2026-12-08) – hotfix
- komunikat o błędnej aktualizacji w potoku pokazuje numer błędu i liczbę błędów do tej pory

### 5.1.2 (2026-12-08) – hotfix
- przy każdym dodaniu aktualizacji do kolejki potoku komunikat pokazuje, ile elementów jest w kolejce

### 5.1.1 (2026-12-08) – hotfix
- oceny widzów z potoku wysyłane na serwer (Atlas) do osobnego pola audience_rating – nasze oceny zostają
- ostatnia średnia ocen widzów widoczna w „3. Wyświetl kolekcję”, a w opcji 11 liczba wysłanych na serwer
- autotest wysyłki na serwer i odporności na błąd serwera (test_pipeline.py: 7/7)

### 5.1.0 (2026-12-08)
- potok producent–konsument (src/pipeline.py): 2 platformy VOD → kolejka z limitem → RatingUpdater → zapis do SQLite
- konsument odporny na błędne aktualizacje (nieznany tytuł, ocena spoza skali) z licznikiem błędów pod Lock
- wątek zapisujący paczkami do tabeli rating_updates, z własnym połączeniem do bazy
- zamykanie od źródła do ujścia z wartownikiem _STOP – żadna aktualizacja nie ginie
- opcja „11. Status potoku ocen” z bilansem, autotesty w test_pipeline.py
- autotesty na GitHub Actions na Linuksie, Windowsie i macOS

### 5.0.0 (2026-12-01)
- wątek w tle CatalogSyncWorker (src/worker.py): symulacja nowych średnich ocen dla tytułów z watchlisty
- licznik i stan wątku chronione przez threading.Lock, powiadomienia przez queue.Queue (limit 100)
- natychmiastowe zatrzymanie wątku przez threading.Event przy wyjściu z programu
- powiadomienia wypisywane przed menu i opcja „11. Status synchronizacji w tle”
- autotesty wątku w test_worker.py

### 4.1.0 (2026-11-24)
- wyszukiwanie w bazie: fragment tytułu, minimalna ocena, status obejrzenia, sortowanie z białej listy
- raport list i platform liczony przez bazę (LEFT JOIN, GROUP BY, HAVING, COALESCE)
- przenoszenie tytułu między listami w jednej transakcji z ROLLBACK
- autotesty: odporność na SQL injection, ROLLBACK i raporty JOIN
- w głównym menu opcja 10: wyszukanie filmu w kolekcji po fragmencie tytułu (tytuł, czas, gatunek)

### 4.0.0 (2026-11-17)
- watchlista w relacyjnej bazie SQLite (data/cinestream.db) zamiast pliku JSON
- dwie tabele: watchlists i media_items, klucz obcy z ON DELETE CASCADE i więzy CHECK
- repozytorium WatchlistRepository: cały SQL w jednym miejscu, zapis w transakcji
- jednorazowa migracja starej watchlisty z JSON do bazy (plik dostaje końcówkę .bak)
- autotesty bazy w test_database.py

### 3.0.3 (2026-11-16)
- dopisek „dni do końca” w tabeli przez polimorfizm (metoda table_note()) zamiast sprawdzania typu
- liczba minut dziennie dla seriali w jednej stałej Series.MINUTES_PER_DAY
- poprawki w sprawozdaniu: diagram klas, przykłady i liczby commitów

### 3.0.2 (2026-11-10)
- w watchliście opcja „Ile dni do końca serialu”: podajesz minuty dziennie, wynik zaokrąglony w górę
- czas w raporcie platform w godzinach i minutach zamiast ułamków godzin
- metoda days_to_finish() tylko dla seriali: ile dni do końca przy godzinie dziennie, widoczna w tabeli obok „HIT”
- autotest test_7_dni_do_konca_serialu
- podgląd pozycji w „Wyświetl kolekcję”: opis (__str__) i podgląd techniczny (__repr__)
- własny __str__ w Movie i Series przez super() (reżyser dla filmu, sezony, odcinki i dni do końca dla serialu)
- autotest test_7_repr_i_str_w_podklasach

### 3.0.1 (2026-11-10)
- klasa bazowa MediaTitle (ABC) i podklasy Movie oraz Series (dziedziczenie i polimorfizm)
- dodawanie filmu albo serialu (reżyser dla filmu, sezony i odcinki dla serialu)
- menedżer kolekcji MediaCatalogManager (łączny czas seansu, waga odtwarzania, raport platform)
- raport platform w menu i kolumna „Typ” w tabeli
- dyskryminator typu ("type") w zapisie JSON i fabryka media_from_dict
- autotesty menedżera w test_manager.py

### 3.0.0 (2026-11-03)
- klasy MediaTitle i Watchlist (programowanie obiektowe)
- watchlista zapisywana w pliku JSON
- oznaczanie filmu jako obejrzany i ocena tylko dla obejrzanych
- autotesty modeli w test_models.py
- tryb offline
- zapis atomowy i backupy
- usprawniona wyszukiwarka
