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
    for _ in range(3):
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

#jo
TESTS = [
    test_1_zapis_paczkami_i_resztka_przy_stop,
    test_2_producent_oddaje_do_kolejki_i_obsluguje_pelna,
    test_3_dwoch_producentow_w_potoku,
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
