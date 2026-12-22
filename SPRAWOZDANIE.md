# Sprawozdanie z Zadania Laboratoryjnego nr 1
**Przedmiot:** Programowanie w języku Python (`IwIK-S1`)  
**Projekt:** CineStream  
**Zespół (Autorzy):**  
1. Mateusz Mazur (nr albumu: 164846) – login Git: `Mateusz863`
2. Jan Olejnik (nr albumu: [164857]) – login Git: `JanOlejnik2006`  
**Data oddania:** [13.10.2026]  

---

## 1. Cel i Zakres Inżynierski Zadania
Zrobiliśmy program w konsoli do zarządzania kolekcją filmów. Można w nim wyświetlić filmy, dodać nowy film, wyszukać film po tytule, filtrować po gatunku lub platformie i sortować. Po wpisaniu błędnych danych program pyta jeszcze raz. Użyliśmy pętli `while`, `match-case`, `try-except`, listy słowników i f-stringów.

W drugiej części dodaliśmy watchlistę („Do obejrzenia”) z łącznym czasem seansu. Główna kolekcja filmów jest teraz w bazie MongoDB Atlas, a plik `data.py` trzyma lokalną watchlistę. Każdy film ma też czas trwania w minutach.

---

## 2. Struktura plików
* `src/db.py` – połączenie z bazą MongoDB Atlas. Adres bazy jest w pliku `.env`, którego nie wrzucamy do gita. `load_movies()` pobiera wszystkie filmy z bazy, a `save_movie()` dodaje nowy film.
* `src/data.py` – lokalna watchlista (`WATCHLIST`). Każdy film to słownik z id, tytułem, gatunkiem, platformą, oceną i czasem trwania. Program sam zapisuje tu zmiany.
* `src/validators.py` – funkcje, które pobierają dane od użytkownika i sprawdzają, czy są poprawne (liczba całkowita, liczba z kropką lub przecinkiem, niepusty tekst).
* `src/services.py` – funkcje do pracy na filmach: tabela, która dopasowuje szerokość kolumn do danych, dodawanie filmu, filtrowanie, sortowanie, wyszukiwanie po tytule, watchlista (dodaj, usuń, łączny czas) i zapis watchlisty do `data.py`.
* `src/main.py` – menu w konsoli, menu watchlisty i pętla główna. Zapamiętuje ustawiony filtr i sortowanie, które działają przy każdym wyświetlaniu, dopóki ich nie zmienimy.

---

## 3. Kluczowy fragment kodu
* funkcja `get_float_input()` działa podobnie do `get_int_input()`, tylko pozwala wpisać liczbę z dokładnością do 0.1. Zrobiliśmy ją do oceniania filmów. Można wpisać kropkę albo przecinek (`7.5` i `7,5` znaczą to samo).
```python
def get_float_input(prompt: str, min_val: float = None, max_val: float = None) -> float:
    while True:
        raw = input(prompt).strip().replace(",", ".")
        if not raw:
            print("Błąd: Pusta wartość.")
            continue
        try:
            value = float(raw)
        except ValueError:
            print(f"Błąd: '{raw}' to nie liczba.")
            continue
        if not math.isfinite(value):
            print("Błąd: Niepoprawna liczba.")
            continue
        if round(value, 1) != value:
            print("Błąd: Maksymalnie jedna cyfra po kropce, np. 7.5")
            continue
        if min_val is not None and value < min_val:
            print(f"Błąd: Wartość < {min_val}")
            continue
        if max_val is not None and value > max_val:
            print(f"Błąd: Wartość > {max_val}")
            continue
        return value
```

**Uzasadnienie wyboru:**  
Ta funkcja pyta o liczbę tak długo, aż użytkownik poda poprawną. Przecinek zamieniamy na kropkę, a gdy ktoś wpisze litery, `float()` rzuca `ValueError`, który łapiemy w `try-except`. Gdy liczba jest spoza zakresu albo ma więcej niż jedną cyfrę po kropce, użytkownik dostaje komunikat i pytanie wraca (`continue`), więc program się nie zatrzymuje.

---

## 4. Testy

### Scenariusz A: poprawne dane
* **Co zrobiliśmy:** opcja 6, dodanie filmu `Avatar`, `Sci-Fi`, `Disney+`, ocena `7,8` (z przecinkiem), czas `162`. Potem opcja 2 (watchlista): dodanie Avatara i Incepcji, wyświetlenie watchlisty.
* **Wynik:**
```text
========================================
   CINESTREAM - KOLEKCJA FILMOWA   
========================================
Filtr: brak | Sortowanie: ID rosnąco
1. Szukaj po tytule
2. Watchlista
3. Wyświetl kolekcję
4. Sortuj
5. Filtruj
6. Dodaj film
7. Wyjście z programu
----------------------------------------
Wybierz opcję [1-7]: 6
Tytuł: Avatar
Gatunek: Sci-Fi
Platforma VOD: Disney+
Ocena [1-10, np. 7.5]: 7,8
Czas trwania [min]: 162
Dodano film o ID 5.
...
Wybierz opcję [1-6]: 2
1. Incepcja (148 min)
2. Gladiator (155 min)
3. Parasite (132 min)
4. Hobbit (169 min)
5. Avatar (162 min)
Wybierz film [1-5]: 5
Dodano film Avatar do watchlisty.
...
Wybierz opcję [1-6]: 1
ID   Tytuł    Gatunek Platforma    Czas Ocena
---------------------------------------------
1    Incepcja Sci-Fi  Netflix   148 min   9.0  HIT
5    Avatar   Sci-Fi  Disney+   162 min   7.8
Łączny czas seansu: 5 h 10 min
```
Avatar zapisał się w bazie MongoDB, a watchlista w `data.py`, więc po ponownym uruchomieniu programu oba nadal są.

### Scenariusz B: błędne dane
* **Co wpisaliśmy:** w menu `abc`; w tytule same spacje; w ocenie `4.42`, `abc`, `11`; w czasie trwania `0`; w wyszukiwarce `xyz`; przy wyborze filmu do watchlisty `9`.
* **Wynik:**
```text
Wybierz opcję [1-7]: abc
Błąd: Nieznana opcja. Wybierz wartość od 1 do 7.
...
Wybierz opcję [1-7]: 6
Tytuł: 
Tekst nie może być pusty.
Tytuł: Test
Gatunek: Dramat
Platforma VOD: Max
Ocena [1-10, np. 7.5]: 4.42
Błąd: Maksymalnie jedna cyfra po kropce, np. 7.5
Ocena [1-10, np. 7.5]: abc
Błąd: 'abc' to nie liczba.
Ocena [1-10, np. 7.5]: 11
Błąd: Wartość > 10
Ocena [1-10, np. 7.5]: 7.5
Czas trwania [min]: 0
Wartośc poza zakresem.
Czas trwania [min]: 90
Dodano film o ID 5.
...
Wybierz opcję [1-7]: 1
Szukana fraza w tytule: xyz
Brak filmów z frazą 'xyz' w tytule.
...
Wybierz opcję [1-6]: 2
1. Incepcja (148 min)
2. Gladiator (155 min)
3. Parasite (132 min)
4. Hobbit (169 min)
5. Test (90 min)
Wybierz film [1-5]: 9
Wartośc poza zakresem.
Wybierz film [1-5]: 1
Dodano film Incepcja do watchlisty.
```
Program za każdym razem pokazał błąd i zapytał jeszcze raz, albo wrócił do menu.

---

## 5. Podział pracy
* **Mateusz Mazur:**
  * Moduły: `src/main.py`, `README.md`, `SPRAWOZDANIE.md`
  * Co zrobił: menu, wybór opcji w menu, komunikaty dla użytkownika, sortowanie, drobne poprawki, oznaczenie HIT dla najlepszych filmów, czas trwania filmu, skrypt wysyłający filmy do MongoDB, przerobienie `data.py` na watchlistę, menu watchlisty z wyborem filmu z listy, filtrowanie i sortowanie w watchliście, tabela dopasowująca szerokość kolumn, wyszukiwarka po tytule, nowa kolejność menu
  * Liczba commitów: 17
* **Jan Olejnik:**
  * Moduły: `src/validators.py`, `src/data.py`, `src/services.py`, `src/db.py`
  * Co zrobił: walidatory, dane startowe, funkcje na filmach, filtrowanie po gatunku i platformie, zapis do pliku, oceny z kropką i przecinkiem, logika sortowania, połączenie z MongoDB, przeniesienie kolekcji do bazy (lista pobierana z bazy przy każdym wyświetleniu), logika watchlisty i łącznego czasu seansu, zapamiętywanie filtra i sortowania
  * Liczba commitów: 21

---

## Źródła wiedzy
* W3Schools – Python Tutorial: https://www.w3schools.com/python/ (m.in. pętle `while`, `try-except`, listy i słowniki, f-stringi, `match-case`)
* Materiały z wykładu (slajdy do Laboratorium 01.1)
* Dokumentacja PyMongo – Tutorial: https://pymongo.readthedocs.io/en/stable/tutorial.html (łączenie z bazą, `find`, `insert_one`, `insert_many`)
* Materiały z wykładu (slajdy do Laboratorium 01.2 – filtrowanie z `casefold()`, wyszukiwanie po ID, wzorzec aktywnego rachunku BrewMaster)

---
---

# Zadanie 2 – Persystencja danych (pliki CSV)

## 1. Cel
Watchlista nie jest już zapisywana w pliku `data.py`, tylko w pliku `data/watchlist.csv`. Cały kod do obsługi plików przenieśliśmy do nowego modułu `storage.py`, więc `main.py` nie otwiera żadnych plików sam. Główna kolekcja filmów zostaje w bazie MongoDB Atlas (zamiast pliku JSON z instrukcji). Program nie wywala się, gdy pliku nie ma, gdy jest uszkodzony albo gdy nie ma połączenia z bazą.

## 2. Zmiany w strukturze plików
* `src/storage.py` – nowy moduł: `load_watchlist()` czyta `data/watchlist.csv` przez `csv.DictReader`, a `save_watchlist()` zapisuje przez `csv.DictWriter`. Ścieżka jest zrobiona przez `pathlib`, a folder `data/` tworzy się sam.
* `data/watchlist.csv` – plik z watchlistą (id, tytuł, gatunek, platforma, ocena, czas). Jest w `.gitignore`, bo zmienia się przy każdym użyciu programu.
* `src/data.py` – trzyma teraz tylko `VIEW`, czyli aktualny filtr i sortowanie.
* `src/db.py` – połączenie z MongoDB czeka maksymalnie 5 sekund, a `main.py` pokazuje komunikat, gdy bazy nie ma.
* `src/services.py` – doszła funkcja `average_rating()` (średnia ocena w watchliście), a stary zapis do `data.py` usunęliśmy.

## 3. Kluczowy fragment kodu
```python
def load_watchlist() -> list:
    try:
        with open(WATCHLIST_FILE, mode="r", newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
    except FileNotFoundError:
        save_watchlist([])
        return []
    watchlist = []
    try:
        for row in rows:
            watchlist.append({
                "id": int(row["id"]),
                "title": row["title"],
                "genre": row["genre"],
                "platform": row["platform"],
                "rating": float(row["rating"]),
                "duration": int(row["duration"]),
            })
    except (KeyError, ValueError, TypeError):
        print(f"Błąd: Plik {WATCHLIST_FILE.name} jest uszkodzony, watchlista zaczyna się od nowa.")
        return []
    return watchlist
```

**Uzasadnienie wyboru:**  
Gdy pliku nie ma (pierwsze uruchomienie), łapiemy `FileNotFoundError`, tworzymy pusty plik z nagłówkiem i zaczynamy z pustą watchlistą. `DictReader` zwraca same napisy, więc id, ocenę i czas zamieniamy z powrotem na liczby, a gdy plik jest uszkodzony (zły format, brak kolumn), łapiemy `ValueError`/`KeyError` i program działa dalej.

## 4. Testy

### Scenariusz A: pierwsze uruchomienie i zapis
* **Co zrobiliśmy:** usunęliśmy folder `data/`, uruchomiliśmy program, w watchliście dodaliśmy Incepcję i film z polskimi znakami. Potem zamknęliśmy i włączyliśmy program jeszcze raz.
* **Wynik:** program sam utworzył `data/watchlist.csv`, a po każdym dodaniu plik od razu się zmieniał:
```text
id,title,genre,platform,rating,duration
1,Incepcja,Sci-Fi,Netflix,9,148
3,Łódź Kaliska ąę,Komedia,CDA,7.5,95
```
Po ponownym uruchomieniu watchlista się wczytała:
```text
1    Incepcja        Sci-Fi  Netflix   148 min   9.0  HIT
3    Łódź Kaliska ąę Komedia CDA        95 min   7.5
Łączny czas seansu: 4 h 3 min
Średnia ocena: 8.2
```

### Scenariusz B: uszkodzony plik i brak bazy
* **Co zrobiliśmy:** w `watchlist.csv` wpisaliśmy `abc` zamiast oceny, potem same śmieci bez nagłówka, a na koniec pusty plik. Osobno uruchomiliśmy program ze złym adresem bazy.
* **Wynik:**
```text
Błąd: Plik watchlist.csv jest uszkodzony, watchlista zaczyna się od nowa.
...
Błąd: Brak połączenia z bazą MongoDB. Sprawdź internet i plik .env.
```
Przy pustym pliku program po prostu pokazał pustą watchlistę. W żadnym przypadku nie było `Traceback` ani `FileNotFoundError` w konsoli.

## 4a. Odporność persystencji (Laboratorium 2.2)

**Co doszło:**
* **Zapis atomowy** – `save_watchlist()` zapisuje najpierw do pliku tymczasowego (`tempfile`), wymusza zapis na dysk (`os.fsync`) i dopiero wtedy podmienia plik przez `os.replace`. Przerwanie programu w trakcie zapisu nie psuje starej watchlisty.
* **Kopie zapasowe z rotacją** – przed każdym zapisem `backup_watchlist()` kopiuje plik do `data/backups/watchlist_RRRRMMDD_GGMMSS.bak` (`shutil.copy2`) i usuwa najstarsze, tak żeby zostały 3.
* **Kwarantanna i auto-naprawa** – gdy `watchlist.csv` jest pusty albo uszkodzony, `repair_watchlist()` przenosi go do `data/corrupted_<data>.csv`, przywraca najnowszą dobrą kopię `.bak`, a gdy takiej nie ma, zaczyna od pustej watchlisty i pokazuje ostrzeżenie.
* **Migracja danych** – `load_movies()` uzupełnia brakujące pola w starszych filmach z bazy (np. brak platformy → „brak”, brak czasu → 0 min).
* **Czas w pliku watchlisty** – w `watchlist.csv` czas trwania zapisujemy jako godzina:minuta (np. `2:28`), a przy wczytywaniu zamieniamy go z powrotem na minuty. W programie czas dalej jest w minutach, a stare pliki z czasem w minutach (`148`) też się wczytują.
* **Katalog filmów w MongoDB** – każdy zapis (`insert_one`) jest w bazie atomowy, więc tam nie trzeba plików tymczasowych.
* **Brak internetu** – gdy nie ma połączenia z bazą (przy starcie albo w trakcie działania), program pokazuje komunikat o braku internetu i informację, że tryb offline będzie dostępny już niedługo, zamiast się wywalać. Połączenie z bazą (`connect=False`) nawiązuje się dopiero przy pierwszym zapytaniu, więc brak internetu nie wywala programu już przy imporcie.
* **Data premiery** – każdy film ma datę premiery (`RRRR-MM-DD`, sprawdzaną przez `get_date_input()`), widoczną w tabeli i dostępną w sortowaniu. Starsze filmy i stara watchlista bez tego pola dostają `-` (migracja przy wczytywaniu).
* **Tryb offline (kopia JSON)** – dodano zapis filmów z bazy do `data/movies_cache.json` i sprawdzanie połączenia, żeby program działał w trybie offline.
* **Kolejkowanie dodawania offline** – dodawanie filmów w trybie offline zapisuje je lokalnie do `data/pending_movies.json`, a po połączeniu z bazą wysyła je na serwer. Jeśli w tym czasie ktoś inny dodał film z tym samym ID, film z kolejki dostaje nowe, wolne ID, więc w bazie nie ma duplikatów.

**Kluczowy fragment kodu:**
```python
def repair_watchlist() -> list:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    corrupted_path = DATA_DIR / f"corrupted_{stamp}.csv"
    os.replace(WATCHLIST_FILE, corrupted_path)
    print(f"[OSTRZEŻENIE] Plik {WATCHLIST_FILE.name} jest uszkodzony, przeniesiono go do {corrupted_path.name}.")
    for backup_path in sorted(BACKUP_DIR.glob("watchlist_*.bak"), reverse=True):
        try:
            watchlist = read_watchlist_file(backup_path)
        except READ_ERRORS:
            continue
        save_watchlist(watchlist)
        print(f"Przywrócono watchlistę z kopii {backup_path.name}.")
        return watchlist
    print("Brak dobrej kopii zapasowej, watchlista zaczyna się od nowa.")
    save_watchlist([])
    return []
```
Uszkodzonego pliku nie kasujemy, tylko odkładamy do kwarantanny, żeby można go było potem obejrzeć. Kopie sprawdzamy od najnowszej i bierzemy pierwszą, która się poprawnie wczytuje.

**Test awaryjny:**
* **Usunięcie pliku:** usunęliśmy folder `data/` → program wystartował z pustą watchlistą i sam utworzył `data/watchlist.csv`.
* **Rotacja kopii:** dodaliśmy 4 filmy w osobnych uruchomieniach → w `data/backups/` zostały 3 najnowsze kopie.
* **Uszkodzenie pliku:** w `watchlist.csv` wpisaliśmy `abc` zamiast id, a potem wyczyściliśmy plik do 0 bajtów:
```text
[OSTRZEŻENIE] Plik watchlist.csv jest uszkodzony, przeniesiono go do corrupted_20261027_185613.csv.
Przywrócono watchlistę z kopii watchlist_20261027_185611.bak.
1    Incepcja Sci-Fi  Netflix   148 min   9.0  HIT
Łączny czas seansu: 2 h 28 min
```
* **Uszkodzenie pliku i wszystkich kopii:**
```text
[OSTRZEŻENIE] Plik watchlist.csv jest uszkodzony, przeniesiono go do corrupted_20261027_185613.csv.
Brak dobrej kopii zapasowej, watchlista zaczyna się od nowa.
```
* **Przerwanie zapisu:** zasymulowaliśmy Ctrl+C w trakcie zapisu → stary `watchlist.csv` został cały, a niedokończony był tylko plik tymczasowy.
W żadnym teście program się nie wywalił i nie pokazał `Traceback`.

## 5. Podział pracy (Zadanie 2)
* **Mateusz Mazur:** podpięcie watchlisty pod `storage.py` w `main.py` i `services.py`, średnia ocena w watchliście, opcja „0. Anuluj” przy wyborze filmu do dodania lub usunięcia, podpowiedź „Czy chodziło o…?” przy literówce w wyszukiwarce, kopie zapasowe z rotacją, uzupełnianie brakujących pól filmów, komunikat o braku internetu, data premiery filmów, sprawozdanie do Zadania 2, status online/offline w menu, tryb offline (filmy z bazy albo z kopii JSON, blokada dodawania offline), sprawozdanie o trybie offline, ponowne łączenie online w menu, drobne poprawki – 16 commitów.
* **Jan Olejnik:** moduł `storage.py` (zapis i odczyt CSV, obsługa braku i uszkodzenia pliku), przeniesienie filtra i sortowania do `data.py`, komunikat przy braku połączenia z bazą, źródła w sprawozdaniu, lepsza wyszukiwarka (bez polskich znaków i wielkości liter, kilka słów w dowolnej kolejności, szukanie też po gatunku i platformie), zapis atomowy watchlisty, kwarantanna uszkodzonego pliku i odtwarzanie z kopii, czas w pliku watchlisty w formacie godzina:minuta, poprawka komunikatu przy braku internetu, sprawdzanie internetu pingiem, zapis atomowy kopii filmów do JSON z kopiami zapasowymi, odczyt kopii JSON z kwarantanną i odtworzeniem z .bak, priorytet wyników zaczynających się od szukanej frazy, data aktualizacji lokalnego zapisu w menu, usunięcie zbędnych źródeł, kolejkowanie dodawania filmów offline, poprawka zajętych ID przy wysyłaniu kolejki – 17 commitów.
* **Łącznie w repozytorium:** Jan Olejnik 83 commitów, Mateusz Mazur 78 commitów (razem z Zadaniem 3, 4, 5 i 6).

---
---

# Zadanie 3 – Programowanie obiektowe (OOP)

## 1. Cel
Zamiast samych słowników mamy teraz klasy w `src/models.py`. Film to obiekt `MediaTitle`, który sam pilnuje poprawności swoich danych, a watchlista to agregat `Watchlist`, który zarządza listą filmów. Program dalej korzysta z MongoDB, a watchlista jest zapisywana jako zagnieżdżony JSON.

## 2. Zmiany w strukturze plików
* `src/models.py` – nowy moduł z dwiema klasami:
  * `MediaTitle` (encja): ID, tytuł, gatunek, platforma, czas trwania, data premiery (z niej liczony jest `year`), `is_watched` i ocena. Pola są chronione przez `@property` z setterami, ID jest tylko do odczytu (bez settera), a `__slots__` blokuje dopisywanie nowych pól. Ma `__repr__`, `__str__`, `__eq__` (po ID), `__lt__` (sortowanie po ocenie malejąco) oraz `to_dict()` i `from_dict()`.
  * `Watchlist` (agregat): dodaje filmy bez duplikatów (`__eq__`), usuwa, oznacza jako obejrzane (`mark_watched`), liczy `total_runtime_hours()` i średnią ocen, ma `to_dict()`/`from_dict()` z zagnieżdżoną listą filmów.
* `test_models.py` – autotesty modeli, uruchamiane przez `python test_models.py`.
* `src/storage.py` – watchlista zapisuje się do `data/watchlist.json` w formacie `{"name": ..., "items": [...]}` (zapis atomowy, kopie `.bak`, kwarantanna jak wcześniej). Stary `watchlist.csv` przenosi się sam przy pierwszym uruchomieniu.
* `src/db.py` – filmy z bazy przechodzą przez `MediaTitle` (`normalize_movies`), a `update_movie()` zapisuje ocenę w bazie.
* `src/main.py` – przy dodawaniu filmu program pyta, czy jest obejrzany (ocena tylko dla obejrzanych). W watchliście doszła opcja „Oznacz jako obejrzany i oceń”.

## 3. Kluczowy fragment kodu
```python
@rating.setter
def rating(self, value: float | None) -> None:
    """Niezmiennik: ocenę można dać tylko obejrzanemu filmowi."""
    if value is None:
        self._rating = None
        return
    if not self._is_watched:
        raise ValueError("Nie można ocenić filmu, który nie jest obejrzany.")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("Ocena musi być liczbą.")
    if not 1.0 <= value <= 10.0:
        raise ValueError(f"Ocena musi być w zakresie 1.0-10.0 (podano: {value}).")
    self._rating = round(float(value), 1)
```

**Uzasadnienie wyboru:**  
To niezmiennik z zadania: oceny 1.0–10.0 nie da się przypisać filmowi, który nie jest obejrzany, bo setter od razu rzuca `ValueError`. Dzięki temu żadna część programu nie może doprowadzić filmu do złego stanu, a menu nie musi tego osobno sprawdzać.

## 4. Testy
* **Autotesty** (`python test_models.py`): poprawne tworzenie obiektów, odrzucenie błędnych danych (`ValueError`), sortowanie przez `__lt__`, round-trip `to_dict()`/`from_dict()` oraz dodatkowo duplikaty, niezmienne ID i `__slots__`:
```text
[OK]   test_1_poprawne_tworzenie
[OK]   test_2_odrzucenie_blednych_danych
[OK]   test_3_sortowanie_lt
[OK]   test_4_round_trip
[OK]   test_5_duplikaty_i_typ
[OK]   test_6_niezmienne_id_i_slots
[OK]   test_7_dni_do_konca_serialu

Wynik: 7/7 testów zaliczonych.
```
* **Dni do końca serialu:** metoda `days_to_finish()` jest tylko w klasie `Series` (film nie ma sezonów i odcinków). Liczy, ile dni zajmie obejrzenie całego serialu przy godzinie dziennie, i zaokrągla w górę. W tabeli pokazuje się na końcu wiersza serialu, podobnie jak „HIT”:
```text
2    Serial Breaking Bad Dramat  Netflix   2008-01-20 2820 min   9.5  HIT  47 dni po 60 min
3    Serial Czarnobyl    Dramat  Max       -          325 min     -  6 dni po 60 min
```
* **Ile dni do końca – w watchliście:** nowa opcja „7. Ile dni do końca serialu” pokazuje tylko seriale z watchlisty. Wybierasz serial, podajesz, ile minut dziennie oglądasz, a program liczy dni i zaokrągla w górę (resztę odcinka też trzeba obejrzeć):
```text
1. Czarnobyl (325 min)
0. Anuluj
Wybierz film [0-1]: 1
Ile minut dziennie oglądasz? [1-1440]: 100
Serial Czarnobyl: 4 dni przy 100 min dziennie (zaokrąglone w górę).
```
* **Dopisek w tabeli bez sprawdzania typu:** tabela nie sprawdza, czy wiersz to film, czy serial. Każda pozycja ma metodę `table_note()`: w `MediaTitle` zwraca pusty tekst, a `Series` ją nadpisuje i zwraca dni do końca. To ten sam polimorfizm co w `runtime_minutes()`. Liczba minut dziennie jest w jednym miejscu, w stałej `Series.MINUTES_PER_DAY = 60`:
```python
def table_note(self) -> str:
    """W tabeli serial pokazuje, ile dni zostało do końca."""
    return f"  {self.days_to_finish()} dni po {self.MINUTES_PER_DAY} min"
```
* **W programie:** film dodany jako nieobejrzany ma ocenę `-`, a po opcji „Oznacz jako obejrzany i oceń” na watchliście dostaje ocenę, która zapisuje się też w bazie (offline tylko na watchliście, z komunikatem):
```text
Film Incepcja oznaczono jako obejrzany z oceną 9.2.
Ocena zapisana też w bazie.
1    Incepcja Sci-Fi  Netflix   2010-07-16 148 min   9.2  HIT
```
* **Przeniesienie starej watchlisty:** `Przeniesiono watchlistę z watchlist.csv do watchlist.json.`

## 4b. Dziedziczenie, polimorfizm i menedżer (Laboratorium 3.2)

**Hierarchia klas:**
```text
                  MediaTitle (ABC)
   wspólne: title_id, title, genre, platform, release_date,
            is_watched, rating, year, mark_watched()
   abstrakcyjne: runtime_minutes(), calculate_playback_weight(), kind_label()
   zwykłe: __str__(), table_note() (domyślnie pusty dopisek)
                         │
          ┌──────────────┴──────────────┐
        Movie                         Series
  duration_min, director      seasons, episodes_per_season,
  type = "movie"              minutes_per_episode, type = "series"
  __str__() + reżyser         __str__() + sezony i odcinki
                              days_to_finish() (tylko serial)
                              table_note() = dni do końca

  Watchlist ──(1:N)──▶ MediaTitle      MediaCatalogManager ──(1:N)──▶ MediaTitle
```

**Co doszło:**
* `MediaTitle` jest teraz **klasą abstrakcyjną** (`ABC`). Nie da się utworzyć jej obiektu (`TypeError`), tylko obiekt podklasy. Podklasy wywołują `super().__init__()` dla wspólnych pól.
* **Polimorfizm:** `Movie` i `Series` mają własne `runtime_minutes()`, `calculate_playback_weight()` i `kind_label()`. Film liczy czas z jednego seansu, a serial z sezonów, odcinków i długości odcinka (waga dolicza 5 minut czołówki na każdy odcinek). Reszta programu wywołuje te metody bez sprawdzania, czy to film, czy serial.
* **Menedżer `MediaCatalogManager`** (`src/manager.py`): dodaje pozycje (pilnuje typu i duplikatów ID), liczy łączny czas seansu, wagę odtwarzania, liczbę filmów i seriali oraz robi raport platform. Menu wyświetla kolekcję, dodaje pozycje i pokazuje raport przez menedżera.
* **Dyskryminator typu:** `to_dict()` dopisuje pole `"type"` (`"movie"` albo `"series"`), a fabryka `media_from_dict()` wybiera klasę ze słownika `MEDIA_REGISTRY`. Stare wpisy bez typu są wczytywane jako filmy.
* W menu: „6. Dodaj film lub serial” (dla filmu pyta o reżysera, dla serialu o sezony i odcinki), „7. Raport platform” i kolumna „Typ” w tabeli.

**Kluczowy fragment – fabryka typów:**
```python
def media_from_dict(data: dict) -> MediaTitle:
    """Fabryka: wybiera klasę po polu "type" bez drabinki if/elif. Stare wpisy bez typu to filmy."""
    type_tag = data.get("type", "movie")
    target_cls = MEDIA_REGISTRY.get(type_tag)
    if target_cls is None:
        raise ValueError(f"Nieznany typ pozycji w danych: {type_tag!r}")
    return target_cls.from_dict(data)
```
Dzięki rejestrowi dodanie nowego rodzaju pozycji to dopisanie jednej klasy i jednej linijki w `MEDIA_REGISTRY`, bez zmieniania kodu, który wczytuje dane.

**Autotesty menedżera** (`python test_manager.py`):
```text
[OK]   test_1_klasa_bazowa_jest_abstrakcyjna
[OK]   test_2_polimorfizm_czasu_i_wagi
[OK]   test_3_menedzer_sumy_i_raport
[OK]   test_4_dyskryminator_typu_round_trip
[OK]   test_5_stare_i_bledne_dane
[OK]   test_6_menedzer_pilnuje_kolekcji
[OK]   test_7_repr_i_str_w_podklasach

Wynik: 7/7 testów zaliczonych.
```

**`__repr__` i `__str__` w podklasach:** każda podklasa ma własny `__repr__`, który zwraca „przepis” na odtworzenie obiektu – test sprawdza, że `eval(repr(obj))` daje taki sam obiekt. `__str__` w `Movie` i `Series` bierze opis z klasy bazowej przez `super().__str__()` i dopisuje swoje: film reżysera, serial sezony, odcinki i dni do końca. W opcji „Wyświetl kolekcję” po tabeli można podać ID i zobaczyć oba opisy:
```text
Podaj ID pozycji do podglądu (0 = pomiń): 1
[01] Film: Incepcja (2010) | Sci-Fi | 148 min | ocena: 9.0 | reż. Christopher Nolan
Podgląd techniczny (repr): Movie(title_id=1, title='Incepcja', genre='Sci-Fi', platform='Netflix', duration_min=148, release_date='2010-07-16', is_watched=True, rating=9.0, director='Christopher Nolan')
```

**Raport platform w programie:**
```text
Platforma          Pozycji Śr. ocena          Czas
Amazon Prime Video       1         -    2 h 35 min
Netflix                  2      9.25   49 h 28 min
Razem: 3 pozycji, 52 h 03 min
```

## 5. Podział pracy (Zadanie 3)
* **Mateusz Mazur:** klasa `MediaTitle` z walidacją i niezmiennikiem oceny, agregat `Watchlist`, zapis watchlisty jako zagnieżdżony JSON i przeniesienie starego CSV, oznaczanie filmu jako obejrzany i ocena w watchliście, sprawozdanie do Zadania 3, klasa bazowa `MediaTitle` (ABC) i podklasa `Movie`, menedżer `MediaCatalogManager`, autotesty `test_manager.py`, raport platform w menu, wywołanie `__repr__` w podglądzie pozycji i `__str__` nadpisany w każdej podklasie, poprawki sprawozdania (diagram klas, przykłady, liczby commitów), historia wersji 3.0.3 w README – 14 commitów.
* **Jan Olejnik:** `__repr__`, `__str__`, `__eq__`, `__lt__`, `to_dict()` i `from_dict()` w `MediaTitle`, autotesty `test_models.py`, filmy w kolekcji przez `MediaTitle`, pole „obejrzany” przy dodawaniu i obsługa filmów bez oceny, podklasa `Series` i fabryka z dyskryminatorem typu, menu przez menedżera i dodawanie filmu lub serialu, historia wersji w README, aktualizacja „Ostatnio dodane” w README, czas w raporcie platform w godzinach i minutach, metoda „dni do końca” tylko dla seriali, opcja „Ile dni do końca serialu” w watchliście, jedna stała minut dziennie dla seriali, dopisek w tabeli przez polimorfizm (`table_note()`) zamiast sprawdzania typu – 13 commitów.

---
---

# Zadanie 4 – Relacyjna baza SQLite (Laboratorium 4.1)

## 1. Cel
Watchlista nie jest już plikiem JSON, tylko leży w relacyjnej bazie SQLite (`data/cinestream.db`). Baza sama pilnuje poprawności danych: ma klucz obcy, więzy `CHECK` i transakcje. Kolekcja filmów zostaje w MongoDB Atlas, a SQLite przechowuje to, co użytkownik trzyma lokalnie, czyli watchlistę. Dzięki temu watchlista działa też bez internetu.

## 2. Zmiany w strukturze plików
* `src/database.py` – nowy moduł:
  * `get_connection()` – otwiera bazę, włącza `PRAGMA foreign_keys = ON` (SQLite domyślnie NIE sprawdza kluczy obcych) i ustawia `row_factory = sqlite3.Row`, żeby czytać kolumny po nazwie,
  * `init_db()` – zakłada tabele przez `CREATE TABLE IF NOT EXISTS`,
  * `media_to_row()` / `row_to_media()` – zamiana obiektu na wiersz tabeli i z powrotem; odczyt idzie przez fabrykę `media_from_dict()` z Zadania 3, więc wraca prawdziwy `Movie` albo `Series`,
  * `WatchlistRepository` – cały SQL watchlisty w jednej klasie: zapis watchlisty z pozycjami, odczyt, dodawanie, usuwanie, zapis oceny, usuwanie watchlisty,
  * `migrate_json_watchlist()` – jednorazowe przeniesienie starej watchlisty z JSON do bazy.
* `src/main.py` – przy starcie otwiera bazę, robi migrację i wczytuje watchlistę. Opcje watchlisty zapisują zmiany przez repozytorium.
* `src/storage.py` – usunęliśmy zapis watchlisty do JSON (zapis atomowy, kopie `.bak` i kwarantanna nie są już potrzebne, bo transakcje robi baza). Został tylko odczyt starego pliku na potrzeby migracji.
* `src/models.py` – czas filmu musi być większy od zera, tak samo jak w `CHECK` w bazie.
* `test_database.py` – autotesty bazy, uruchamiane przez `python test_database.py`.

## 3. Schemat bazy (relacja 1:N)
```text
watchlists                         media_items
-----------                        -----------
watchlist_id  PK  ◀──────────┐     item_id        PK
name          NOT NULL       └──── watchlist_id   FK, ON DELETE CASCADE
created_at    NOT NULL             media_id       (ID z kolekcji), UNIQUE z watchlist_id
                                   title, genre, platform   NOT NULL
                                   release_date, year
                                   rating         CHECK (rating BETWEEN 1.0 AND 10.0)
                                   is_watched     CHECK (is_watched IN (0, 1))
                                   duration_min   CHECK (duration_min > 0)
                                   type, director, seasons, episodes_per_season, minutes_per_episode
```
Jedna watchlista ma wiele pozycji. Kolumny z instrukcji to `title`, `year`, `rating`, `is_watched` i `duration_min`. Resztę dodaliśmy, żeby z wiersza dało się odtworzyć film albo serial (pole `type` to dyskryminator typu z Zadania 3). `UNIQUE (watchlist_id, media_id)` sprawia, że baza sama nie wpuści tego samego filmu drugi raz.

## 4. Kluczowy fragment kodu
Zapis watchlisty razem z pozycjami w jednej transakcji. `with self._conn:` robi `COMMIT`, jeśli wszystko się udało, albo `ROLLBACK`, jeśli coś poleci (np. `CHECK`), więc nie powstanie watchlista bez pozycji. Wszystkie wartości idą przez znaki zapytania, a nie przez f-stringi:
```python
def save_watchlist(self, watchlist: Watchlist) -> int:
    """Transakcja: watchlista i wszystkie jej pozycje zapisują się razem albo wcale."""
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with self._conn:
        cur = self._conn.execute(
            "INSERT INTO watchlists (name, created_at) VALUES (?, ?);",
            (watchlist.name, created_at),
        )
        watchlist_id = cur.lastrowid
        rows = [media_to_row(media, watchlist_id) for media in watchlist.items]
        self._conn.executemany(INSERT_ITEM, rows)
    return watchlist_id
```

**Migracja:** działa tylko wtedy, gdy w bazie nie ma jeszcze żadnej watchlisty (`SELECT COUNT(*)`). Czyta `data/watchlist.json` dotychczasowym `from_dict()`, zapisuje przez repozytorium, a plik zmienia nazwę na `watchlist.json.bak`. Drugie uruchomienie niczego nie dubluje.
```text
Przeniesiono watchlistę z pliku JSON do bazy SQLite (7 pozycji).
```

## 5. Testy
Testy działają na bazie w pamięci RAM (`:memory:`), więc nie ruszają naszych danych:
```text
python test_database.py
[OK]   test_1_schemat_z_kluczem_obcym
[OK]   test_2_klucz_obcy_blokuje_sierote
[OK]   test_3_repozytorium_zapis_i_odczyt
[OK]   test_4_kaskadowe_usuwanie
[OK]   test_5_migracja_z_json
[OK]   test_6_wiezy_check_i_duplikaty

Wynik: 6/6 testów zaliczonych.
```
* **test 1:** obie tabele istnieją, klucz obcy wskazuje na `watchlists` i ma `ON DELETE CASCADE`, `PRAGMA foreign_keys` jest włączone.
* **test 2:** pozycja z nieistniejącym `watchlist_id` rzuca `sqlite3.IntegrityError`.
* **test 3:** repozytorium zapisuje watchlistę z filmem i serialem i odczytuje ją bez zmian (serial wraca jako `Series`).
* **test 4:** po usunięciu watchlisty `COUNT(*)` jej pozycji wynosi 0.
* **test 5:** migracja przenosi pozycję z pliku JSON, robi `.bak`, a drugie uruchomienie nic nie dodaje.
* **test 6:** `CHECK` odrzuca ocenę 11, `is_watched = 2` i czas 0, a `UNIQUE` blokuje ten sam film drugi raz.

Stare testy dalej przechodzą: `test_models.py` 7/7, `test_manager.py` 7/7.

## 6. Podział pracy (Zadanie 4)
* **Mateusz Mazur:** repozytorium watchlisty z transakcyjnym zapisem i odczytem, dodawanie, usuwanie i ocena pozycji w repozytorium, autotesty `test_database.py`, test więzów `CHECK` i duplikatów, usunięcie starego zapisu watchlisty do JSON, sprawozdanie do Zadania 4, raporty list i platform (`LEFT JOIN`, `GROUP BY`, `HAVING`, `COALESCE`), opcja „Raport list i platform” w watchliście, autotesty raportów, sprawozdanie i README do części 2, drobne poprawki formatowania – 11 commitów.
* **Jan Olejnik:** połączenie z SQLite i schemat tabel `watchlists` oraz `media_items`, zamiana obiektu na wiersz tabeli i z powrotem (czas filmu większy od zera), migracja watchlisty z JSON do SQLite, watchlista w menu zapisywana w bazie przez repozytorium, historia wersji 4.0.0 w README, druga wyszukiwarka w głównym menu („10. Wyciągnięcie filmu z bazy”: tytuł, czas i gatunek), wyszukiwanie w bazie z białą listą sortowania, opcja „Szukaj w bazie” w watchliście, transakcja przenoszenia tytułu między listami z `ROLLBACK`, autotesty SQL injection i `ROLLBACK` – 10 commitów.
* **Łącznie w repozytorium:** Jan Olejnik 83 commitów, Mateusz Mazur 78 commitów.

## 7. Bezpieczny SQL, JOIN i transakcje (Laboratorium 4.2)

**Audyt bezpieczeństwa.** Wszystkie zapytania w `database.py` przekazują wartości przez parametry (`?` albo `:nazwa`), a nie przez f-stringi. Jedyne miejsce, gdzie do SQL trafia tekst z f-stringa, to nazwa kolumny w `ORDER BY` – tej nie da się podać przez `?`, więc sprawdzamy ją białą listą `ALLOWED_SORT_COLUMNS`. Wszystko spoza listy daje `ValueError`.

**Filtrowanie (`search_items`).** Szuka po fragmencie tytułu (`LIKE`), minimalnej ocenie i statusie „obejrzany”, sortuje po kolumnie z białej listy. W programie: watchlista → „8. Szukaj w bazie (filtr)”.

**Analityka (`watchlist_report`, `platform_report`).** Kluczowe zapytanie – raport list:
```sql
SELECT
    w.watchlist_id,
    w.name,
    COUNT(m.item_id) AS titles,
    COALESCE(SUM(m.duration_min), 0) AS total_min,
    COALESCE(ROUND(AVG(m.rating), 2), 0.0) AS avg_rating
FROM watchlists AS w
LEFT JOIN media_items AS m ON w.watchlist_id = m.watchlist_id
GROUP BY w.watchlist_id, w.name
HAVING COUNT(m.item_id) >= ?
ORDER BY total_min DESC;
```
`LEFT JOIN` zostawia też puste listy, `COUNT(m.item_id)` liczy tylko prawdziwe pozycje (a nie wiersz z NULL), `COALESCE` zamienia brak danych na 0, a `HAVING` odrzuca listy z za małą liczbą tytułów. Drugi raport (`platform_report`) używa `JOIN` i `GROUP BY m.platform`. Całe liczenie robi baza, bez pętli w Pythonie. W programie: watchlista → „9. Raport list i platform”:
```text
--- RAPORT LIST ---
Do obejrzenia | tytułów: 7 | czas: 33 h 53 min | średnia ocena: 8.50

--- PLATFORMY NA TWOJEJ LIŚCIE ---
CDA | tytułów: 1 | obejrzane: 1 | czas: 3 h 44 min
Netflix | tytułów: 1 | obejrzane: 0 | czas: 2 h 28 min
```

**Transakcja z wycofaniem (`move_item`).** Przeniesienie tytułu między listami to dwa kroki w jednym `with conn:` – usunięcie z listy A i dodanie do listy B. Jeśli na liście B ten film już jest, `UNIQUE` rzuca `IntegrityError` i baza robi `ROLLBACK`: usunięcie z listy A też zostaje cofnięte, więc film nie znika.

**Scenariusz testu bezpieczeństwa.** Wpisujemy jako szukany tytuł `' OR '1'='1`. Przy f-stringu zapytanie zamieniłoby się w warunek zawsze prawdziwy i zwróciło całą tabelę. U nas to zwykły tekst w parametrze, więc wynik jest pusty. Próba sortowania po `title; DROP TABLE media_items` kończy się `ValueError`, a tabela zostaje.

**Testy po rozszerzeniu:**
```text
[OK]   test_7_odpornosc_na_sql_injection
[OK]   test_8_rollback_przy_przenoszeniu
[OK]   test_9_raport_list_left_join
[OK]   test_10_raport_platform

Wynik: 10/10 testów zaliczonych.
```

---
---

# Zadanie 5 – Wątek roboczy w tle (Laboratorium 5.1)

## 1. Cel
Do tej pory program „zamarzał” na `input()` – nic nie działo się, dopóki użytkownik czegoś nie wpisał. Dodaliśmy wątek roboczy, który działa w tle niezależnie od menu: co jakiś czas symuluje napływ nowej średniej ocen widzów dla tytułów z naszej watchlisty. Powiadomienia z wątku program wypisuje przed każdym wyświetleniem menu.

## 2. Zmiany w strukturze plików
* `src/worker.py` – nowa klasa `CatalogSyncWorker`:
  * `sync_once()` – jedna aktualizacja: losuje tytuł z watchlisty i nową ocenę, zwiększa licznik pod `threading.Lock` i wrzuca powiadomienie do `queue.Queue`,
  * `start()` / `stop()` / `is_alive()` – sterowanie wątkiem; `stop()` ustawia `threading.Event` i czeka na wątek przez `join(timeout=1.0)`,
  * `drain_alerts()` – zabiera z kolejki wszystkie czekające powiadomienia,
  * `updates_count()`, `last_ratings()` – bezpieczny podgląd stanu (odczyt pod `Lock`, `last_ratings` zwraca kopię),
  * `set_titles()` – podmiana listy tytułów po zmianie watchlisty.
* `src/main.py` – wątek startuje razem z programem i jest zatrzymywany przy wyjściu (`try`/`finally`), powiadomienia wypisuje `print_sync_alerts()` przed menu, po dodaniu lub usunięciu filmu z watchlisty wątek dostaje nową listę tytułów, a opcja „11. Status synchronizacji w tle” pokazuje stan wątku.
* `test_worker.py` – autotesty wątku, uruchamiane przez `python test_worker.py`.

## 3. Kluczowy fragment kodu
Pętla wątku. `wait(timeout=...)` działa jak `sleep`, ale budzi się od razu po `stop()` (zwraca wtedy `True`), więc nawet przy interwale 20 s program zamyka się natychmiast:
```python
def _run(self) -> None:
    """Pętla wątku: wait() śpi interval sekund, ale budzi się od razu po stop() i wtedy zwraca True."""
    while not self._stop_event.wait(timeout=self._interval):
        self.sync_once()
```
Wspólny stan zmieniamy tylko pod zamkiem. `self._updates += 1` to w rzeczywistości trzy kroki (odczyt, dodanie, zapis) i bez `Lock` dwa wątki mogłyby zgubić aktualizację:
```python
with self._lock:
    if not self._titles:
        return None
    title = self._random.choice(self._titles)
    rating = round(self._random.uniform(5.0, 10.0), 1)
    self._updates += 1
    self._last_ratings[title] = rating
```

**Dlaczego tak, a nie inaczej:**
* Wątek nie robi `print()` – tekst wkleiłby się w środek tego, co użytkownik wpisuje przy `input()`. Zamiast tego wrzuca powiadomienie do `queue.Queue`, a wypisuje je wątek główny.
* Kolejka ma limit 100 (`maxsize=100`), żeby powiadomienia nie zalały pamięci, gdy nikt ich nie odbiera.
* Wątek nie dotyka SQLite ani Mongo – pracuje na liście tytułów w pamięci. Połączenie `sqlite3` z wątku głównego nie może być używane w innym wątku.
* `daemon=True` to tylko zabezpieczenie na wypadek awarii programu – normalnie wątek zamykamy jawnie przez `stop()` w bloku `finally`.

W programie:
```text
[SYNC] Incepcja: nowa średnia ocen widzów 5.5
[SYNC] Toy Story: nowa średnia ocen widzów 9.2

========================================
   CINESTREAM - KOLEKCJA FILMOWA
...
Wybierz opcję [1-11]: 11

Wątek synchronizacji: działa | co 20 s | aktualizacji: 3
  Incepcja: 5.5
  Toy Story: 9.2
  test: 9.7
```

## 4. Testy
Testy używają krótkich interwałów (0.02 s), żeby trwały ułamek sekundy, i czekają na konkretny stan zamiast na stały czas:
```text
python test_worker.py
[OK]   test_1_start_i_aktywnosc_watku
[OK]   test_2_praca_w_tle_i_kolejka
[OK]   test_3_lock_brak_wyscigu
[OK]   test_4_natychmiastowe_zatrzymanie
[OK]   test_5_odswiezenie_listy_i_limit_kolejki

Wynik: 5/5 testów zaliczonych.
```
* **test 1:** po `start()` wątek żyje (`is_alive()`), po `stop()` już nie.
* **test 2:** wątek sam robi aktualizacje w tle, a każda trafia do kolejki – liczba powiadomień zgadza się z licznikiem.
* **test 3:** 8 wątków naraz woła po 500 razy `sync_once()` – licznik musi wynosić dokładnie 4000.
* **test 4:** przy interwale 5 s `stop()` zamyka wątek w czasie poniżej 0.5 s.
* **test 5:** przy pustej watchliście nic się nie dzieje, `set_titles()` podmienia listę, a kolejka nie przyjmie więcej niż 100 powiadomień.

## 5. Podział pracy (Zadanie 5)
* **Mateusz Mazur:** autotesty wątku w `test_worker.py`, test odświeżania listy i limitu kolejki, opcja „Status synchronizacji w tle” w menu, sprawozdanie i README do Zadania 5, konsument `RatingUpdater` odporny na błędne aktualizacje, potok `RatingPipeline` z dwoma producentami i zamykaniem od źródła do ujścia, autotesty potoku (bilans, błędny element, wygaszenie wątków), sprawozdanie i README do części 2, numer błędu i liczba błędów w komunikacie konsumenta (hotfix 5.1.3) – 9 commitów.
* **Jan Olejnik:** klasa `CatalogSyncWorker` ze stanem pod `Lock` i kolejką powiadomień, wątek w tle z `Event` (start, stop i natychmiastowe zatrzymanie), synchronizacja w tle w programie i powiadomienia przed menu, odświeżanie listy tytułów wątku po zmianie watchlisty, autotesty na GitHub Actions (Linux, Windows, macOS), producenci oddający aktualizacje do wspólnej kolejki, wątek zapisujący paczkami do SQLite, potok ocen w programie z bilansem w menu, autotesty wątku zapisującego i producentów, osobny status testów dla `main` i `develop` w README, oceny widzów z potoku wysyłane na serwer i widoczne w kolekcji (hotfix 5.1.1), liczba elementów w kolejce przy każdym dodaniu (hotfix 5.1.2 i 5.1.4) – 13 commitów.
* **Łącznie w repozytorium:** Jan Olejnik 83 commitów, Mateusz Mazur 78 commitów.

## 6. Potok producent–konsument i SQLite w wątkach (Laboratorium 5.2)

**Schemat potoku** (`src/pipeline.py`):
```text
CatalogSyncWorker "Netflix" ─┐
                             ├─▶ Queue(maxsize=200) ─▶ RatingUpdater ─▶ BatchDbWriter ─▶ rating_updates (SQLite)
CatalogSyncWorker "Max" ─────┘        (producenci)      (konsument)    (wątek zapisujący,
                                                                         własne połączenie)
```
* **Producenci:** dwie instancje `CatalogSyncWorker` z Zadania 5.1 (dwie platformy VOD) wrzucają aktualizacje ocen do wspólnej kolejki. Kolejka ma limit (`maxsize`), więc gdy konsument nie nadąża, `put(timeout=0.5)` czeka, a potem kończy się `queue.Full` – aktualizacja jest odrzucana z komunikatem i liczona jako „odrzucona”.
* **Konsument `RatingUpdater`:** sprawdza każdą aktualizację. Nieznany tytuł albo ocena spoza 1–10 to błąd tej jednej aktualizacji: `try/except Exception` łapie go, licznik błędów rośnie pod `Lock`, komunikat trafia do alertów, a wątek obsługuje kolejne. `task_done()` jest w `finally`, więc wywoła się zawsze.
* **Wątek zapisujący `BatchDbWriter`:** jako jedyny pisze do bazy i sam otwiera swoje połączenie (`sqlite3.connect(..., timeout=5.0)` wewnątrz `_run()`). Zbiera wiersze i zapisuje je paczkami – jedno `executemany` w `with conn:` na 10 wierszy albo po chwili ciszy w kolejce – zamiast osobnego `COMMIT` na każdy wiersz.

**Kolejność zamykania (od źródła do ujścia):**
1. `stop()` producentów – nie powstają nowe aktualizacje,
2. wartownik `_STOP` do kolejki konsumenta – konsument najpierw obsłuży wszystko, co było przed nim (kolejka FIFO), dopiero potem się kończy,
3. `stop()` wątku zapisującego – jego własny wartownik, a przed wyjściem zapis ostatniej, niepełnej paczki.

Wartownik to `_STOP = object()` porównywany przez `is`, a nie `None`, bo `None` mógłby być zwykłą daną. Zamykanie siedzi w `finally` pętli menu, więc wykona się także po błędzie.

**Kluczowy fragment – konsument odporny na błędy:**
```python
def _run(self) -> None:
    while True:
        item = self._inbox.get()
        try:
            if item is _STOP:
                break
            self._writer.submit(self._check(item))
            with self._lock:
                self._processed += 1
        except Exception as error:
            # błąd jednej aktualizacji, a nie całego wątku – konsument działa dalej
            with self._lock:
                self._errors += 1
            try:
                self._alerts.put_nowait(f"[BŁĄD] {item!r}: {error}")
            except queue.Full:
                pass
        finally:
            self._inbox.task_done()
```

**W programie** opcja „11. Status potoku ocen” pokazuje bilans:
```text
Potok ocen: aktywne wątki 4 z 4 | producenci co 20 s
Wyprodukowano: 12 | przetworzono: 12 | błędne: 0 | zapisano: 10 | odrzucono: 0
Wszystkich aktualizacji w bazie (rating_updates): 10
```
„Zapisano” może być chwilowo mniejsze niż „przetworzono” – reszta czeka w niepełnej paczce i zapisze się po chwili ciszy albo przy wyjściu z programu.

**Testy (`python test_pipeline.py`):**
```text
[OK]   test_1_zapis_paczkami_i_resztka_przy_stop
[OK]   test_2_producent_oddaje_do_kolejki_i_obsluguje_pelna
[OK]   test_3_dwoch_producentow_w_potoku
[OK]   test_4_bilans_wyprodukowano_rowna_sie_zapisano
[OK]   test_5_bledny_element_nie_zabija_konsumenta
[OK]   test_6_wygaszenie_wszystkich_watkow_i_pelna_kolejka
[OK]   test_7_wysylka_na_serwer_po_kazdej_paczce

Wynik: 7/7 testów zaliczonych.
```
* **test 1:** 25 wierszy przy paczce 10 – dwie pełne paczki i resztka 5 zapisana przy `stop()`.
* **test 2:** producent przy pełnej kolejce odrzuca aktualizację i zgłasza to w alercie.
* **test 3:** obie platformy (dwaj producenci) zapisują aktualizacje w bazie.
* **test 4:** bilans – wysłano 30, zapisano 30, w bazie 30 wierszy.
* **test 5:** nieznany tytuł, ocena 42 i zupełnie zły element dają 3 błędy, a 2 poprawne aktualizacje i tak trafiają do bazy.
* **test 6:** wszystkie 4 wątki gasną po `shutdown()`, a pełna kolejka kończy się `queue.Full`.

**Hotfix 5.1.1 – oceny widzów na serwerze.** Po zapisaniu każdej paczki wątek zapisujący przekazuje ją dalej (funkcja `on_saved`), a program wysyła ostatnią średnią ocen widzów do MongoDB Atlas, do osobnego pola `audience_rating` – nasze własne oceny (`rating`) zostają nietknięte. Offline nic nie jest wysyłane, a błąd serwera tylko zwiększa licznik „nieudane wysyłki” i nie zatrzymuje wątku. W „3. Wyświetl kolekcję” pod tabelą widać ostatnią ocenę widzów dla każdego tytułu, a opcja 11 pokazuje, ile wysłano na serwer. **Hotfix 5.1.2:** każde dodanie aktualizacji do kolejki potoku kończy komunikat liczbą elementów w kolejce (`qsize()`), np. `[SYNC Netflix] Incepcja: nowa średnia ocen widzów 8.3 | liczba elementów w kolejce: 2`. Komunikat i tak idzie przez kolejkę alertów, więc wypisuje go wątek główny przed menu, a nie sam producent. Test `test_7_wysylka_na_serwer_po_kazdej_paczce` sprawdza, że wszystkie zapisane wiersze idą dalej i że awaria „serwera” nie zabija wątku.

**Hotfix 5.1.3:** komunikat o błędnej aktualizacji podaje, który to błąd z kolei i ile błędów było do tej pory, np. `[BŁĄD] #3 {...}: ocena 42.0 spoza skali 1-10 | błędów do tej pory: 3`. Numer jest odczytywany pod tym samym `Lock`, pod którym rośnie licznik, więc dwa błędy nie dostaną tego samego numeru.

Testy działają na pliku tymczasowym (`tempfile`), bo baza `:memory:` jest prywatna dla jednego połączenia, a tu piszą i czytają różne wątki. Wszystkie testy odpalają się też same na GitHub Actions na Linuksie, Windowsie i macOS (`.github/workflows/testy.yml`).

---
---

# Zadanie 6 – Testy jednostkowe pytest (Laboratorium 6.1)

## 1. Cel
Nasze testy były zwykłymi skryptami `python test_*.py` z własną pętlą `TESTS`. Pierwszy błąd przerywał cały plik, a goły `AssertionError` nie pokazywał wartości. Przenieśliśmy wszystkie testy do katalogu `tests/` i przepisaliśmy je na **pytest**: sam znajduje testy, pokazuje wartości obu stron porównania i uruchamia każdy przypadek osobno.

## 2. Struktura
```text
pytest.ini              # testpaths = tests, pythonpath = . src
tests/
├── conftest.py         # wspólne fikstury: repo (baza w tmp_path + yield) i watchlist
├── test_models.py      # MediaTitle, Movie, Series, Watchlist
├── test_manager.py     # MediaCatalogManager, dyskryminator typu
├── test_database.py    # SQLite: klucze obce, CHECK, SQL injection, ROLLBACK, raporty
├── test_worker.py      # CatalogSyncWorker: Thread, Event, Lock, Queue
├── test_pipeline.py    # potok producent–konsument, zapis paczkami, zasypywanie
└── test_cinestream.py  # średnia ważona ocen, baza, monkeypatch losowania
```
Uruchomienie: `pip install pytest` (raz), potem `python -m pytest -v`. Te same testy odpalają się na GitHub Actions na Linuksie, Windowsie i macOS.

## 3. Wymagania punktu kontrolnego
* **Struktura i skala:** katalog `tests/` z `conftest.py` i **71 testów** (z parametryzacją każdy zestaw liczy się osobno).
* **Fikstura z `tmp_path` i `yield`:** `repo` w `conftest.py` tworzy świeżą bazę w katalogu tymczasowym dla każdego testu i po teście zamyka połączenie. Tak samo działają fikstury `worker` (po teście zatrzymuje wątek) i `pipeline` (po teście `shutdown()`).
* **Parametryzacja i wyjątki:** np. `test_srednia_wazona_ocen` (5 zestawów ocen i wag, `pytest.approx`), `test_wiezy_check` (3 złe wiersze), `test_bledny_element_nie_zabija_konsumenta` (4 rodzaje popsutych danych). `pytest.raises` jest w kilkunastu testach, np. pusta lista ocen, ocena spoza skali, nieznany typ, klucz obcy.
* **Izolacja zależności:** `monkeypatch` podmienia losowanie tytułu i oceny w `CatalogSyncWorker` (wynik zawsze ten sam), a `MagicMock` udaje serwer Atlas w teście wysyłki (`side_effect=len`) i jego awarię (`side_effect=ConnectionError`).

## 4. Kluczowy fragment – parametryzacja i fikstura
```python
@pytest.mark.parametrize(
    "ratings, weights, expected",
    [
        ([8.0], [120], 8.0),
        ([8.0, 6.0], [1, 1], 7.0),
        ([9.0, 5.0], [148, 90], 7.49),
        ([10.0, 1.0, 5.5], [2820, 90, 0], 9.72),
        ([7.3, 7.3, 7.3], [1, 5, 9], 7.3),
    ],
    ids=["jeden_film", "rowne_wagi", "dluzszy_film_wazy_wiecej", "serial_vs_film_waga_zero", "te_same_oceny"],
)
def test_srednia_wazona_ocen(ratings, weights, expected):
    assert weighted_rating(ratings, weights) == pytest.approx(expected)
```
```python
@pytest.fixture
def repo(tmp_path):
    """Świeża baza SQLite w katalogu tymczasowym dla każdego testu; po teście zamykamy połączenie."""
    repository = WatchlistRepository(get_connection(tmp_path / "test.db"))
    yield repository
    repository._conn.close()
```

## 5. Nowe rzeczy w programie
* **Średnia ważona ocen** (`weighted_rating` w `services.py`): w watchliście pod zwykłą średnią widać „Średnia ważona czasem seansu” – dłuższy film albo serial liczy się bardziej. Pusta lista, ocena spoza 1–10 albo złe wagi kończą się `ValueError`.
* **Zasypywanie potoku** (opcja „12. Zasyp potok ocenami”): podajemy, ile ocen wygenerować (1–1000) i ile milisekund konsument ma „pracować” nad każdą (0–2000). Osobny wątek każe producentom generować oceny jedna po drugiej, więc kolejka dochodzi do limitu 200 i producenci czekają na miejsce, a przy pracy dłuższej niż 0.5 s na ocenę pojawia się `queue.Full`. Opcja 11 pokazuje, ile teraz czeka w kolejce. Przy wyjściu z programu zasypywanie jest przerywane, a czas pracy zerowany, więc zamknięcie trwa ułamek sekundy i nic nie ginie.

## 6. Wynik
```text
python -m pytest -v
...
71 passed
```

## 7. Podział pracy (Zadanie 6)
* **Mateusz Mazur:** migracja testów wątku i potoku do `tests/` (fikstury `worker` i `pipeline`, `MagicMock` serwera), testy CineStream z bazą w `tmp_path` i `monkeypatch` losowania, testy zasypywania potoku (zapchana kolejka i `queue.Full`), sprawozdanie i README do Zadania 6 – 4 commity.
* **Jan Olejnik:** `pytest.ini`, `conftest.py` i migracja testów modeli, menedżera i bazy, GitHub Actions z pytest, średnia ważona ocen z testami `parametrize` i `raises`, opcja zasypania potoku z ustawianym czasem pracy konsumenta, większa kolejka potoku (limit 200 zamiast 20), wydanie 6.0.1 – 5 commitów.
* **Łącznie w repozytorium:** Jan Olejnik 83 commitów, Mateusz Mazur 78 commitów.

# Zadanie 6, część 2 – Profilowanie i optymalizacja (Laboratorium 6.2)

## 1. Cel
Zmierzyć, co w programie jest naprawdę wolne, przyspieszyć to i udowodnić testami, że wyniki się nie zmieniły. Wszystkie pomiary robi skrypt `python benchmark.py`.

## 2. Jak mierzymy
* **Dane:** 5000 filmów i 200 zapytań o tagi z `random.Random(42)`, więc przy każdym uruchomieniu są takie same.
* **Czas:** mediana z 5 pomiarów `time.perf_counter()`, bez `print` w mierzonym kodzie.
* **Równoważność:** `compare()` najpierw sprawdza `assert`, że wersja przed i po daje ten sam wynik, a dopiero potem mierzy czas.

## 3. Wąskie gardło znalezione przez cProfile
Przed optymalizacją (budowanie kolekcji z 5000 filmów):
```text
         12806400 function calls in 0.878 seconds
   Ordered by: internal time
   List reduced from 45 to 4 due to restriction <4>
   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
     5000    0.510    0.000    0.830    0.000 benchmark.py:79(find)
 12512500    0.321    0.000    0.321    0.000 models.py:33(title_id)
     5000    0.011    0.000    0.020    0.000 _strptime.py:516(_strptime)
     5000    0.005    0.000    0.036    0.000 models.py:214(from_dict)
```
`add()` przy każdym filmie wołało `find()`, a `find()` przeglądało całą listę. Widać to po `ncalls`: 5000 dodanych filmów to ponad 12,5 miliona odczytów `title_id`, czyli O(n²).

Po optymalizacji `find()` nie ma już w czołówce:
```text
         313901 function calls in 0.045 seconds
   Ordered by: internal time
   List reduced from 46 to 4 due to restriction <4>
   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
     5000    0.010    0.000    0.019    0.000 _strptime.py:516(_strptime)
     5000    0.005    0.000    0.035    0.000 models.py:214(from_dict)
    63474    0.003    0.000    0.003    0.000 {method 'get' of 'dict' objects}
    36948    0.002    0.000    0.002    0.000 {built-in method builtins.isinstance}
```

## 4. Co zmieniliśmy
* **Słownik ID w menedżerze** (`manager.py`): `find()` bierze pozycję ze słownika `_by_id`, zamiast przeglądać listę. Budowanie kolekcji to teraz O(n).
* **Indeks odwrócony** (`tag_index.py`): `TagIndex` raz buduje `dict[str, set]` (tag → pozycje, które go mają), a szukanie po kilku tagach to część wspólna zbiorów. W programie jest to opcja „13. Szukaj po tagach” (gatunek, platforma, film/serial).
* **Indeksy SQLite** (`database.py`): `idx_media_items_watchlist` na `watchlist_id` i `idx_media_items_rating` na `rating`.
* **Zapytanie z filtrem oceny:** warunek `(:min_rating IS NULL OR rating >= :min_rating)` nie pozwalał użyć indeksu. Teraz `search_query()` dokłada tylko te warunki, które podał użytkownik. Wartości dalej idą przez parametry, a kolumna sortowania z białej listy.

## 5. Tabela czasów
| Co mierzymy | Przed [ms] | Po [ms] | Przyspieszenie |
|---|---:|---:|---:|
| Budowanie kolekcji (add/find) | 170.26 | 11.66 | 14.6x |
| Szukanie po tagach | 113.49 | 8.16 | 13.9x |
| SQLite: filtr po ocenie | 0.29 | 0.12 | 2.4x |
| SQLite: raport list (N+1 -> JOIN) | 1.06 | 0.84 | 1.3x |

Czasy zależą od komputera (te są z MacBooka Jana), dlatego przy każdym uruchomieniu trochę się różnią.

## 6. Plan zapytań (EXPLAIN QUERY PLAN)
```text
Filtr oceny  PRZED: SCAN media_items
Filtr oceny  PO:    SEARCH media_items USING INDEX idx_media_items_rating (rating>?)
Klucz obcy   PRZED: SEARCH media_items USING INDEX sqlite_autoindex_media_items_1 (watchlist_id=?)
Klucz obcy   PO:    SEARCH media_items USING INDEX idx_media_items_watchlist (watchlist_id=?)
```
* **Ocena:** bez indeksu SQLite czyta całą tabelę (`SCAN`), z indeksem przechodzi od razu do pasujących wierszy (`SEARCH ... USING INDEX`).
* **Klucz obcy:** tutaj `SEARCH` był już wcześniej, bo więz `UNIQUE (watchlist_id, media_id)` sam zakłada indeks zaczynający się od `watchlist_id`. Nasz osobny indeks jest mniejszy i SQLite go wybiera, ale nie było tu przejścia ze `SCAN`.
* **Koszt:** każdy indeks trzeba aktualizować przy zapisie, więc zakładamy tylko te dwa.

## 7. Zapytania N+1
Raport list liczony w pętli wysyła 501 zapytań (1 o listy i 500 o ich pozycje), co widać w `ncalls` metody `execute`. Nasz `watchlist_report()` robi to samo jednym `LEFT JOIN` z `GROUP BY`. Czas różni się niewiele, bo SQLite działa w tym samym procesie i nie ma opóźnienia sieci. Przy bazie na serwerze każde zapytanie to osobna podróż przez sieć. Test `test_raport_wysyla_jedno_zapytanie` pilnuje, żeby raport dalej był jednym zapytaniem.

## 8. Przepełnienie kolejki potoku
Opcja „14. Sprawdź przepełnienie kolejki” (`check_overflow()` w `pipeline.py`) zapycha osobną kolejkę z takim samym limitem jak w potoku i sprawdza, czy następny element kończy się błędem `queue.Full`. Prawdziwe oceny i serwer nie są przy tym ruszane.
```text
W kolejce zmieściło się elementów: 200
Element nr 201: wystąpił błąd queue.Full – limit kolejki działa.
```

## 9. Wynik testów
```text
python -m pytest -v
...
127 passed
```
To 71 testów z części 1 i 56 nowych, w tym testy równoważności wersji przed i po oraz test przepełnienia kolejki potoku (`pytest.raises(queue.Full)`). `python benchmark.py` odpala się też na GitHub Actions na trzech systemach.

## 10. Podział pracy (Zadanie 6, część 2)
* **Mateusz Mazur:** indeksy SQLite i `explain_plan`, filtr oceny korzystający z indeksu z testem równoważności, część SQLite w `benchmark.py` (plany zapytań, N+1 kontra `JOIN`), opcja „13. Szukaj po tagach”, opcja „14. Sprawdź przepełnienie kolejki” z testami, sprawozdanie i README do części 2 – 7 commitów.
* **Jan Olejnik:** indeks odwrócony `TagIndex` z testami, słownik ID w menedżerze kolekcji, `benchmark.py` z danymi syntetycznymi, pomiarem czasu, `cProfile` i testami równoważności, test przepełnienia kolejki potoku – 4 commity.
* **Łącznie w repozytorium:** Jan Olejnik 83 commitów, Mateusz Mazur 78 commitów.
