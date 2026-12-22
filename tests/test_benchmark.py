#jo
import pytest
import benchmark

#jo
def test_dane_syntetyczne_sa_powtarzalne():
    assert benchmark.RECORDS >= 5000
    assert benchmark.make_movies(50) == benchmark.make_movies(50)
    assert benchmark.make_queries(20) == benchmark.make_queries(20)

#jo
@pytest.mark.parametrize("count", [0, 1, 300], ids=["pusto", "jeden", "trzysta"])
def test_rownowaznosc_budowania_kolekcji(count):
    rows = benchmark.make_movies(count)
    assert benchmark.build_catalog_slow(rows) == benchmark.build_catalog_fast(rows)

#jo
@pytest.mark.parametrize("count", [0, 1, 300], ids=["pusto", "jeden", "trzysta"])
def test_rownowaznosc_szukania_po_tagach(count):
    rows, queries = benchmark.make_movies(count), benchmark.make_queries(40)
    assert benchmark.search_tags_slow(rows, queries) == benchmark.search_tags_fast(rows, queries)

#jo
def test_compare_wykrywa_inny_wynik():
    with pytest.raises(AssertionError, match="inny wynik"):
        benchmark.compare("test", lambda: 1, lambda: 2)

#jo
def test_profil_pokazuje_waskie_gardlo():
    report = benchmark.profile_call(benchmark.build_catalog_slow, benchmark.make_movies(300))
    assert "tottime" in report and "(find)" in report

#mm
def test_rownowaznosc_zapytan_sqlite():
    repo = benchmark.make_repository(benchmark.make_movies(300))
    assert benchmark.rating_search_slow(repo) == benchmark.rating_search_fast(repo) != []
    assert benchmark.report_n_plus_1(repo) == benchmark.report_single_join(repo)
    repo._conn.close()

#mm
def test_raport_wysyla_jedno_zapytanie():
    """set_trace_callback zapisuje każde zapytanie wysłane do SQLite – tak widać różnicę między N+1 a JOIN."""
    repo = benchmark.make_repository(benchmark.make_movies(100))
    queries = []
    repo._conn.set_trace_callback(queries.append)
    benchmark.report_n_plus_1(repo)
    assert len(queries) == 1 + 10
    queries.clear()
    benchmark.report_single_join(repo)
    assert len(queries) == 1
    repo._conn.close()
