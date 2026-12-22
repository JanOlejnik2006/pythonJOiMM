#jo (edit:mm)
import cProfile
import io
import pstats
import random
import statistics
import sys
import time
from pathlib import Path

#jo
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from database import WatchlistRepository, explain_plan, get_connection
from manager import MediaCatalogManager
from models import Watchlist, media_from_dict
from services import normalize_text
from tag_index import TagIndex, media_tags

#jo
SEED = 42
RECORDS = 5000
QUERIES = 200
GENRES = ["Sci-Fi", "Dramat", "Komedia", "Horror", "Akcja", "Animacja", "Fantasy", "Kryminał"]
PLATFORMS = ["Netflix", "Max", "Disney+", "SkyShowtime", "CDA"]

#jo
def make_movies(count: int = RECORDS) -> list[dict]:
    """Dane syntetyczne: stałe ziarno, więc przy każdym uruchomieniu są identyczne."""
    rng = random.Random(SEED)
    movies = []
    for number in range(1, count + 1):
        watched = rng.random() < 0.7
        movies.append({
            "type": "movie",
            "id": number,
            "title": f"Film {rng.randint(1, count)}",
            "genre": ", ".join(rng.sample(GENRES, rng.randint(1, 2))),
            "platform": rng.choice(PLATFORMS),
            "duration": rng.randint(60, 200),
            "release_date": f"{rng.randint(1970, 2026)}-01-01",
            "is_watched": watched,
            "rating": round(rng.uniform(1, 10), 1) if watched else None,
            "director": "nieznany",
        })
    return movies

#jo
def make_queries(count: int = QUERIES) -> list[list[str]]:
    rng = random.Random(SEED)
    return [[rng.choice(GENRES), rng.choice(PLATFORMS)] for _ in range(count)]

#jo
def measure_ms(func, *args, repeats: int = 5) -> float:
    """Mediana z kilku pomiarów – jeden przypadkowo wolny przebieg nie psuje wyniku."""
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        func(*args)
        samples.append((time.perf_counter() - start) * 1000)
    return statistics.median(samples)

#jo
def profile_call(func, *args, top: int = 4) -> str:
    """Wycinek z cProfile: funkcje, które same (tottime) zużyły najwięcej czasu."""
    profiler = cProfile.Profile()
    profiler.enable()
    try:
        func(*args)
    finally:
        profiler.disable()
    stream = io.StringIO()
    pstats.Stats(profiler, stream=stream).strip_dirs().sort_stats("tottime").print_stats(top)
    return "\n".join(line.rstrip() for line in stream.getvalue().splitlines() if line.strip())

#jo
class SlowCatalog(MediaCatalogManager):
    """Menedżer sprzed optymalizacji: find() przegląda całą listę, a add() woła go za każdym razem – O(n^2)."""

    def find(self, title_id: int):
        for media in self._catalog:
            if media.title_id == title_id:
                return media
        return None

#jo
def build_catalog_slow(rows: list[dict]) -> list[dict]:
    return SlowCatalog([media_from_dict(row) for row in rows]).as_dicts()

#jo
def build_catalog_fast(rows: list[dict]) -> list[dict]:
    return MediaCatalogManager.from_dicts(rows).as_dicts()

#jo
def search_tags_slow(rows: list[dict], queries: list[list[str]]) -> list[list[int]]:
    """Przed: dla każdego zapytania pętla po wszystkich filmach i szukanie tagu w liście."""
    tags_of = [list(media_tags(row)) for row in rows]
    results = []
    for query in queries:
        wanted = [normalize_text(tag) for tag in query]
        found = []
        for row, tags in zip(rows, tags_of):
            if all(tag in tags for tag in wanted):
                found.append(row["id"])
        results.append(found)
    return results

#jo
def search_tags_fast(rows: list[dict], queries: list[list[str]]) -> list[list[int]]:
    """Po: indeks odwrócony budujemy raz (czas budowy też liczymy), potem tylko część wspólna zbiorów."""
    index = TagIndex(rows)
    return [[row["id"] for row in index.search(query)] for query in queries]

#mm
LIST_SIZE = 10
MIN_RATING = 9.8

#mm
OLD_RATING_SQL = """
SELECT * FROM media_items
WHERE title LIKE :pattern AND (:min_rating IS NULL OR rating >= :min_rating)
ORDER BY title ASC, item_id ASC;
"""

#mm
def make_repository(rows: list[dict]) -> WatchlistRepository:
    """Baza w pamięci: filmy podzielone na watchlisty po 10 pozycji."""
    repo = WatchlistRepository(get_connection(":memory:"))
    for start in range(0, len(rows), LIST_SIZE):
        items = [media_from_dict(row) for row in rows[start:start + LIST_SIZE]]
        repo.save_watchlist(Watchlist(f"Lista {start // LIST_SIZE + 1}", items))
    return repo

#mm
def rating_search_slow(repo: WatchlistRepository) -> list[int]:
    """Przed: warunek (:x IS NULL OR ...) nie pozwala użyć indeksu – pełny skan tabeli."""
    rows = repo._conn.execute(OLD_RATING_SQL, {"pattern": "%%", "min_rating": MIN_RATING}).fetchall()
    return [row["item_id"] for row in rows]

#mm
def rating_search_fast(repo: WatchlistRepository) -> list[int]:
    sql, params = repo.search_query(min_rating=MIN_RATING)
    return [row["item_id"] for row in repo._conn.execute(sql, params).fetchall()]

#mm
def report_n_plus_1(repo: WatchlistRepository) -> list[dict]:
    """Antywzorzec N+1: jedno zapytanie o listy, a potem osobne zapytanie dla każdej z nich."""
    report = []
    for row in repo._conn.execute("SELECT watchlist_id, name FROM watchlists;").fetchall():
        totals = repo._conn.execute(
            "SELECT COUNT(*) AS titles, COALESCE(SUM(duration_min), 0) AS total_min, "
            "COALESCE(ROUND(AVG(rating), 2), 0.0) AS avg_rating FROM media_items WHERE watchlist_id = ?;",
            (row["watchlist_id"],),
        ).fetchone()
        report.append({**dict(row), **dict(totals)})
    return sorted(report, key=lambda row: row["watchlist_id"])

#mm
def report_single_join(repo: WatchlistRepository) -> list[dict]:
    """Raport z programu: te same dane jednym zapytaniem LEFT JOIN + GROUP BY."""
    return sorted(repo.watchlist_report(), key=lambda row: row["watchlist_id"])

#mm
def print_plans(repo: WatchlistRepository) -> None:
    """EXPLAIN QUERY PLAN filtra oceny i klucza obcego: bez naszych indeksów i z nimi."""
    sql, params = repo.search_query(min_rating=MIN_RATING)
    foreign_key_sql = "SELECT * FROM media_items WHERE watchlist_id = ?;"
    without = make_repository([])
    without._conn.execute("DROP INDEX idx_media_items_rating;")
    without._conn.execute("DROP INDEX idx_media_items_watchlist;")
    print("Filtr oceny  PRZED:", explain_plan(without._conn, sql, params)[0])
    print("Filtr oceny  PO:   ", explain_plan(repo._conn, sql, params)[0])
    print("Klucz obcy   PRZED:", explain_plan(without._conn, foreign_key_sql, (1,))[0])
    print("Klucz obcy   PO:   ", explain_plan(repo._conn, foreign_key_sql, (1,))[0])
    without._conn.close()

#jo
def compare(name: str, slow, fast, *args) -> dict:
    """Najpierw równoważność wyników, dopiero potem pomiar czasu."""
    assert slow(*args) == fast(*args), f"{name}: wersja szybka daje inny wynik!"
    before = measure_ms(slow, *args)
    after = measure_ms(fast, *args)
    return {"name": name, "before_ms": before, "after_ms": after, "speedup": before / after}

#jo
def print_table(results: list[dict]) -> None:
    print(f"{'Co mierzymy':<34} {'Przed [ms]':>11} {'Po [ms]':>9} {'Szybciej':>9}")
    print("-" * 66)
    for row in results:
        print(f"{row['name']:<34} {row['before_ms']:>11.2f} {row['after_ms']:>9.2f} {row['speedup']:>8.1f}x")

#jo (edit:mm)
def main():
    rows, queries = make_movies(), make_queries()
    repo = make_repository(rows)
    print(f"Dane: {len(rows)} filmów, {len(queries)} zapytań o tagi (ziarno {SEED})")
    print("\n=== cProfile PRZED: budowanie kolekcji ===")
    print(profile_call(build_catalog_slow, rows))
    print("\n=== cProfile PO: budowanie kolekcji ===")
    print(profile_call(build_catalog_fast, rows))
    print("\n=== cProfile: raport N+1 (zwróć uwagę na ncalls metody execute) ===")
    print(profile_call(report_n_plus_1, repo))
    print("\n=== EXPLAIN QUERY PLAN ===")
    print_plans(repo)
    results = [
        compare("Budowanie kolekcji (add/find)", build_catalog_slow, build_catalog_fast, rows),
        compare("Szukanie po tagach", search_tags_slow, search_tags_fast, rows, queries),
        compare("SQLite: filtr po ocenie", rating_search_slow, rating_search_fast, repo),
        compare("SQLite: raport list (N+1 -> JOIN)", report_n_plus_1, report_single_join, repo),
    ]
    repo._conn.close()
    print("\n=== Czasy (mediana z 5 pomiarów, wyniki przed i po są identyczne) ===")
    print_table(results)

#jo
if __name__ == "__main__":
    main()
