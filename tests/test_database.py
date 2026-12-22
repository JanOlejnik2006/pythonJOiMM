#mm (edit:jo)
import json
import sqlite3
import pytest
from benchmark import make_movies
from database import DDL_INDEXES, explain_plan, migrate_json_watchlist
from models import Movie, Series, Watchlist

#mm (edit:jo)
def test_schemat_z_kluczem_obcym(repo):
    tables = {row["name"] for row in repo._conn.execute("SELECT name FROM sqlite_master WHERE type = 'table';")}
    assert {"watchlists", "media_items"} <= tables
    fk = repo._conn.execute("PRAGMA foreign_key_list(media_items);").fetchone()
    assert fk["table"] == "watchlists"
    assert fk["on_delete"] == "CASCADE"
    assert repo._conn.execute("PRAGMA foreign_keys;").fetchone()[0] == 1

#mm (edit:jo)
def test_klucz_obcy_blokuje_sierote(repo):
    with pytest.raises(sqlite3.IntegrityError):
        repo.add_item(999, Movie(1, "Incepcja", "Sci-Fi", "Netflix", 148))
    assert repo._conn.execute("SELECT COUNT(*) FROM media_items;").fetchone()[0] == 0

#mm (edit:jo)
def test_repozytorium_zapis_i_odczyt(repo, watchlist):
    watchlist_id = repo.save_watchlist(watchlist)
    loaded = repo.load_watchlist(watchlist_id)
    assert loaded == watchlist
    assert repo.count_items(watchlist_id) == 2
    assert type(loaded.items[1]) is Series
    assert loaded.items[0].rating == 9.0
    assert loaded.items[1].runtime_minutes() == 2820

#mm (edit:jo)
def test_kaskadowe_usuwanie(repo, watchlist):
    watchlist_id = repo.save_watchlist(watchlist)
    repo.delete_watchlist(watchlist_id)
    assert repo.count_items(watchlist_id) == 0
    assert repo.count_watchlists() == 0

#mm (edit:jo)
def test_migracja_z_json(repo, tmp_path):
    data = {"name": "Do obejrzenia", "items": [
        {"type": "movie", "id": 1, "title": "Incepcja", "genre": "Sci-Fi", "platform": "Netflix",
         "release_date": "2010-07-16", "is_watched": False, "rating": None, "duration": "2:28"},
    ]}
    json_path = tmp_path / "watchlist.json"
    json_path.write_text(json.dumps(data), encoding="utf-8")
    assert migrate_json_watchlist(repo, json_path) == 1
    assert not json_path.exists()
    assert (tmp_path / "watchlist.json.bak").exists()
    assert migrate_json_watchlist(repo, json_path) == 0
    loaded = repo.load_watchlist(repo.first_watchlist_id())
    assert loaded.items[0].title == "Incepcja"
    assert loaded.items[0].runtime_minutes() == 148

#mm (edit:jo)
@pytest.mark.parametrize(
    "rating, is_watched, duration",
    [(11.0, 0, 100), (None, 2, 100), (None, 0, 0)],
    ids=["ocena_11", "is_watched_2", "czas_0"],
)
def test_wiezy_check(repo, rating, is_watched, duration):
    watchlist_id = repo.save_watchlist(Watchlist())
    with pytest.raises(sqlite3.IntegrityError):
        with repo._conn:
            repo._conn.execute(
                "INSERT INTO media_items (watchlist_id, media_id, title, genre, platform, rating, is_watched, duration_min) "
                "VALUES (?, 1, 'Test', 'Dramat', 'Netflix', ?, ?, ?);",
                (watchlist_id, rating, is_watched, duration),
            )

#mm (edit:jo)
def test_unique_blokuje_duplikat(repo):
    watchlist_id = repo.save_watchlist(Watchlist())
    movie = Movie(1, "Incepcja", "Sci-Fi", "Netflix", 148)
    repo.add_item(watchlist_id, movie)
    with pytest.raises(sqlite3.IntegrityError):
        repo.add_item(watchlist_id, movie)
    assert repo.count_items(watchlist_id) == 1

#jo
@pytest.mark.parametrize("attack", ["' OR '1'='1", "%' OR 1=1 --"], ids=["tautologia", "komentarz_sql"])
def test_odpornosc_na_sql_injection(repo, watchlist, attack):
    repo.save_watchlist(watchlist)
    assert repo.search_items(attack) == []
    assert len(repo.search_items("")) == 2

#jo
def test_biala_lista_sortowania_i_filtry(repo, watchlist):
    repo.save_watchlist(watchlist)
    with pytest.raises(ValueError, match="Niedozwolona kolumna"):
        repo.search_items("", sort_by="title; DROP TABLE media_items")
    assert len(repo.search_items("Incep")) == 1
    assert [m.title for m in repo.search_items("", min_rating=9.0)] == ["Incepcja"]
    assert [m.title for m in repo.search_items("", is_watched=False)] == ["Breaking Bad"]

#jo
def test_rollback_przy_przenoszeniu(repo):
    movie = Movie(1, "Incepcja", "Sci-Fi", "Netflix", 148)
    first = repo.save_watchlist(Watchlist("Lista A", [movie]))
    second = repo.save_watchlist(Watchlist("Lista B", [movie]))
    with pytest.raises(sqlite3.IntegrityError):
        repo.move_item(movie, first, second)
    assert repo.count_items(first) == 1, "ROLLBACK powinien przywrócić film na liście A"
    third = repo.save_watchlist(Watchlist("Lista C"))
    repo.move_item(movie, first, third)
    assert repo.count_items(first) == 0
    assert repo.count_items(third) == 1

#mm (edit:jo)
def test_raport_list_left_join(repo, watchlist):
    full = repo.save_watchlist(watchlist)
    empty = repo.save_watchlist(Watchlist("Pusta lista"))
    report = {row["watchlist_id"]: row for row in repo.watchlist_report()}
    assert report[full]["titles"] == 2
    assert report[full]["total_min"] == 148 + 2820
    assert report[full]["avg_rating"] == pytest.approx(9.0)
    assert report[empty]["titles"] == 0
    assert report[empty]["total_min"] == 0
    assert report[empty]["avg_rating"] == 0.0
    assert [row["name"] for row in repo.watchlist_report(min_titles=1)] == ["Do obejrzenia"]

#mm (edit:jo)
def test_raport_platform(repo, watchlist):
    watchlist.add(Movie(3, "Gladiator", "Historyczny", "Max", 155))
    watchlist_id = repo.save_watchlist(watchlist)
    report = repo.platform_report(watchlist_id)
    assert [row["platform"] for row in report] == ["Netflix", "Max"]
    assert report[0]["titles"] == 2
    assert report[0]["watched"] == 1
    assert [row["platform"] for row in repo.platform_report(watchlist_id, min_titles=2)] == ["Netflix"]

#mm
@pytest.mark.parametrize(
    "sql, index",
    [
        ("SELECT * FROM media_items WHERE watchlist_id = ?;", "idx_media_items_watchlist"),
        ("SELECT * FROM media_items WHERE rating >= ?;", "idx_media_items_rating"),
    ],
    ids=["klucz_obcy", "ocena"],
)
def test_zapytania_korzystaja_z_indeksow(repo, sql, index):
    plan = " ".join(explain_plan(repo._conn, sql, (1,)))
    assert "SEARCH" in plan and index in plan and "SCAN" not in plan

#mm
def test_bez_indeksu_oceny_jest_pelny_skan(repo):
    repo._conn.execute("DROP INDEX idx_media_items_rating;")
    sql = "SELECT * FROM media_items WHERE rating >= ?;"
    assert "SCAN" in explain_plan(repo._conn, sql, (9,))[0]
    for index_sql in DDL_INDEXES:
        repo._conn.execute(index_sql)
    assert "SEARCH" in explain_plan(repo._conn, sql, (9,))[0]

#mm
def test_filtr_oceny_korzysta_z_indeksu(repo):
    sql, params = repo.search_query("a", min_rating=9.0, sort_by="rating")
    assert explain_plan(repo._conn, sql, params) == ["SEARCH media_items USING INDEX idx_media_items_rating (rating>?)"]
    sql, params = repo.search_query("a")
    assert "SCAN" in explain_plan(repo._conn, sql, params)[0], "LIKE '%a%' bez oceny musi przejrzeć wszystko"

#mm
@pytest.mark.parametrize("phrase", ["", "film 1", "nie ma"], ids=["wszystko", "fragment", "brak"])
@pytest.mark.parametrize("min_rating", [None, 1.0, 7.5])
@pytest.mark.parametrize("is_watched", [None, True, False])
def test_filtry_daja_to_samo_co_zwykla_petla(repo, phrase, min_rating, is_watched):
    """Test równoważności: SQL z indeksem i zwykłe filtrowanie w Pythonie muszą zwrócić te same pozycje."""
    movies = [Movie.from_dict(row) for row in make_movies(60)]
    repo.save_watchlist(Watchlist("Test", movies))
    expected = [
        movie.title_id for movie in movies
        if phrase in movie.title.lower()
        and (min_rating is None or (movie.rating is not None and movie.rating >= min_rating))
        and (is_watched is None or movie.is_watched == is_watched)
    ]
    found = repo.search_items(phrase, min_rating, is_watched)
    assert sorted(movie.title_id for movie in found) == sorted(expected)
    assert [movie.title for movie in found] == sorted(movie.title for movie in found)
