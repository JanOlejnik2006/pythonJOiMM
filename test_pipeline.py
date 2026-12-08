#jo
import queue
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

#jo
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from pipeline import BatchDbWriter, RatingPipeline
from worker import CatalogSyncWorker

#jo
TITLES = {"Incepcja": 1, "Gladiator": 2, "Breaking Bad": 3}

#jo
def count_rows(db_path: Path) -> int:
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute("SELECT COUNT(*) FROM rating_updates;").fetchone()[0]
    finally:
        conn.close()

#jo
def test_1_zapis_paczkami_i_resztka_przy_stop():
    with tempfile.TemporaryDirectory() as folder:
        db_path = Path(folder) / "test.db"
        writer = BatchDbWriter(db_path, batch_size=10, flush_every=5.0)
        writer.start()
        for number in range(25):
            writer.submit((1, "Incepcja", "Netflix", 7.0 + number % 3))
        writer.stop()
        assert not writer.is_alive()
        assert writer.saved_count() == 25, "2 pełne paczki po 10 + resztka 5 zapisana przy stop()"
        assert count_rows(db_path) == 25

#jo
def test_2_producent_oddaje_do_kolejki_i_obsluguje_pelna():
    sink: queue.Queue = queue.Queue(maxsize=2)
    producer = CatalogSyncWorker(list(TITLES), platform="Netflix", sink=sink, seed=1)
    assert producer.sync_once().endswith("| liczba elementów w kolejce: 1")
    assert producer.sync_once().endswith("| liczba elementów w kolejce: 2")
    producer.sync_once()
    assert sink.qsize() == 2
    update = sink.get_nowait()
    assert update["platform"] == "Netflix" and update["title"] in TITLES
    assert producer.dropped_count() == 1, "Trzecia aktualizacja nie zmieściła się w kolejce"
    assert any("kolejka potoku pełna" in alert for alert in producer.drain_alerts())

#jo
def test_3_dwoch_producentow_w_potoku():
    with tempfile.TemporaryDirectory() as folder:
        db_path = Path(folder) / "test.db"
        pipeline = RatingPipeline(db_path, TITLES, interval=0.01, flush_every=0.05)
        pipeline.start()
        time.sleep(0.2)
        pipeline.shutdown()
        conn = sqlite3.connect(db_path)
        try:
            platforms = {row[0] for row in conn.execute("SELECT DISTINCT platform FROM rating_updates;")}
        finally:
            conn.close()
        assert platforms == {"Netflix", "Max"}, "Obie platformy (dwaj producenci) powinny coś zapisać"

#mm
def make_pipeline(db_path: Path) -> RatingPipeline:
    """Potok z bardzo długim interwałem: producenci w tle nic nie robią, więc wiemy dokładnie, ile wysłaliśmy."""
    return RatingPipeline(db_path, TITLES, interval=60.0, queue_size=5, batch_size=4, flush_every=0.05)

#mm
def test_4_bilans_wyprodukowano_rowna_sie_zapisano():
    with tempfile.TemporaryDirectory() as folder:
        db_path = Path(folder) / "test.db"
        pipeline = make_pipeline(db_path)
        pipeline.start()
        for number in range(30):
            assert pipeline.submit({"platform": "test", "title": "Incepcja", "rating": 5 + number % 5})
        pipeline.shutdown()
        stats = pipeline.stats()
        assert stats["wyprodukowano"] == 30
        assert stats["zapisano"] == 30, "Wartownik na końcu kolejki – nic nie może zginąć przy zamykaniu"
        assert count_rows(db_path) == 30

#mm
def test_5_bledny_element_nie_zabija_konsumenta():
    with tempfile.TemporaryDirectory() as folder:
        db_path = Path(folder) / "test.db"
        pipeline = make_pipeline(db_path)
        pipeline.start()
        updates = [
            {"platform": "test", "title": "Incepcja", "rating": 8.0},
            {"platform": "test", "title": "Nie ma takiego", "rating": 8.0},
            {"platform": "test", "title": "Gladiator", "rating": 42},
            "zupełnie zły element",
            {"platform": "test", "title": "Breaking Bad", "rating": 9.5},
        ]
        for update in updates:
            pipeline.submit(update)
        pipeline.shutdown()
        stats = pipeline.stats()
        assert stats["bledy"] == 3
        assert stats["przetworzono"] == 2 and stats["zapisano"] == 2
        assert count_rows(db_path) == 2
        alerts = [alert for alert in pipeline.drain_alerts() if alert.startswith("[BŁĄD]")]
        assert len(alerts) == 3
        assert [alert.split()[1] for alert in alerts] == ["#1", "#2", "#3"], "Każdy błąd ma swój numer z kolei"
        assert alerts[-1].endswith("błędów do tej pory: 3")
        assert any("nieznany tytuł" in alert for alert in alerts)
        assert any("spoza skali" in alert for alert in alerts)

#mm
def test_6_wygaszenie_wszystkich_watkow_i_pelna_kolejka():
    with tempfile.TemporaryDirectory() as folder:
        db_path = Path(folder) / "test.db"
        pipeline = make_pipeline(db_path)
        pipeline.start()
        assert pipeline.threads_alive() == 4, "2 producentów + konsument + wątek zapisujący"
        started = time.perf_counter()
        pipeline.shutdown()
        assert time.perf_counter() - started < 2.0
        assert pipeline.threads_alive() == 0
    full = RatingPipeline(":memory:", TITLES, queue_size=1)
    assert full.submit({"platform": "test", "title": "Incepcja", "rating": 7.0})
    assert not full.submit({"platform": "test", "title": "Incepcja", "rating": 7.0}), "Pełna kolejka – queue.Full po 0.5 s"
    assert full.stats()["odrzucono"] == 1

#jo
def test_7_wysylka_na_serwer_po_kazdej_paczce():
    with tempfile.TemporaryDirectory() as folder:
        sent_rows: list[tuple] = []
        def fake_server(rows: list) -> int:
            sent_rows.extend(rows)
            return len(rows)
        pipeline = RatingPipeline(Path(folder) / "test.db", TITLES, interval=60.0, batch_size=4, flush_every=0.05, on_saved=fake_server)
        pipeline.start()
        for number in range(10):
            pipeline.submit({"platform": "test", "title": "Gladiator", "rating": 6 + number % 4})
        pipeline.shutdown()
        assert len(sent_rows) == 10 and pipeline.stats()["na_serwer"] == 10, "Każdy zapisany wiersz idzie też na serwer"
        assert pipeline.latest_ratings(Path(folder) / "test.db")[0]["title"] == "Gladiator"
        def broken_server(rows: list) -> int:
            raise ConnectionError("serwer nie odpowiada")
        broken = RatingPipeline(Path(folder) / "test2.db", TITLES, interval=60.0, flush_every=0.05, on_saved=broken_server)
        broken.start()
        broken.submit({"platform": "test", "title": "Incepcja", "rating": 7.0})
        broken.shutdown()
        stats = broken.stats()
        assert stats["zapisano"] == 1 and stats["bledy_serwera"] == 1, "Błąd serwera nie zabija wątku zapisującego"

#jo
TESTS = [
    test_1_zapis_paczkami_i_resztka_przy_stop,
    test_2_producent_oddaje_do_kolejki_i_obsluguje_pelna,
    test_3_dwoch_producentow_w_potoku,
    test_4_bilans_wyprodukowano_rowna_sie_zapisano,
    test_5_bledny_element_nie_zabija_konsumenta,
    test_6_wygaszenie_wszystkich_watkow_i_pelna_kolejka,
    test_7_wysylka_na_serwer_po_kazdej_paczce,
]

#jo
def main():
    failed = 0
    for test in TESTS:
        try:
            test()
            print(f"[OK]   {test.__name__}")
        except AssertionError as error:
            failed += 1
            print(f"[BŁĄD] {test.__name__}: {error}")
    print(f"\nWynik: {len(TESTS) - failed}/{len(TESTS)} testów zaliczonych.")
    if failed:
        raise SystemExit(1)

#jo
if __name__ == "__main__":
    main()
