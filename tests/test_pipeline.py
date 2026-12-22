#jo (edit:mm)
import queue
import sqlite3
import time
from unittest.mock import MagicMock
import pytest
from pipeline import BatchDbWriter, RatingPipeline
from worker import CatalogSyncWorker

#jo
TITLES = {"Incepcja": 1, "Gladiator": 2, "Breaking Bad": 3}

#jo
def count_rows(db_path) -> int:
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute("SELECT COUNT(*) FROM rating_updates;").fetchone()[0]
    finally:
        conn.close()

#mm
@pytest.fixture
def pipeline(tmp_path):
    """Potok z bardzo długim interwałem: producenci w tle nic nie robią, więc wiemy dokładnie, ile wysłaliśmy."""
    rating_pipeline = RatingPipeline(tmp_path / "test.db", TITLES, interval=60.0, queue_size=5, batch_size=4, flush_every=0.05)
    rating_pipeline.start()
    yield rating_pipeline
    rating_pipeline.shutdown()

#jo (edit:mm)
def test_zapis_paczkami_i_resztka_przy_stop(tmp_path):
    db_path = tmp_path / "test.db"
    writer = BatchDbWriter(db_path, batch_size=10, flush_every=5.0)
    writer.start()
    for number in range(25):
        writer.submit((1, "Incepcja", "Netflix", 7.0 + number % 3))
    writer.stop()
    assert not writer.is_alive()
    assert writer.saved_count() == 25, "2 pełne paczki po 10 + resztka 5 zapisana przy stop()"
    assert count_rows(db_path) == 25

#jo (edit:mm)
def test_producent_oddaje_do_kolejki_i_obsluguje_pelna():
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

#jo (edit:mm)
def test_dwoch_producentow_w_potoku(tmp_path):
    db_path = tmp_path / "test.db"
    rating_pipeline = RatingPipeline(db_path, TITLES, interval=0.01, flush_every=0.05)
    rating_pipeline.start()
    time.sleep(0.2)
    rating_pipeline.shutdown()
    conn = sqlite3.connect(db_path)
    try:
        platforms = {row[0] for row in conn.execute("SELECT DISTINCT platform FROM rating_updates;")}
    finally:
        conn.close()
    assert platforms == {"Netflix", "Max"}, "Obie platformy (dwaj producenci) powinny coś zapisać"

#mm
def test_bilans_wyprodukowano_rowna_sie_zapisano(pipeline, tmp_path):
    for number in range(30):
        assert pipeline.submit({"platform": "test", "title": "Incepcja", "rating": 5 + number % 5})
    pipeline.shutdown()
    stats = pipeline.stats()
    assert stats["wyprodukowano"] == 30
    assert stats["zapisano"] == 30, "Wartownik na końcu kolejki – nic nie może zginąć przy zamykaniu"
    assert count_rows(tmp_path / "test.db") == 30

#mm
@pytest.mark.parametrize(
    "bad_update, message",
    [
        ({"platform": "test", "title": "Nie ma takiego", "rating": 8.0}, "nieznany tytuł"),
        ({"platform": "test", "title": "Gladiator", "rating": 42}, "spoza skali"),
        ({"platform": "test", "title": "Gladiator"}, "rating"),
        ("zupełnie zły element", "string indices"),
    ],
    ids=["nieznany_tytul", "ocena_42", "brak_oceny", "nie_slownik"],
)
def test_bledny_element_nie_zabija_konsumenta(pipeline, tmp_path, bad_update, message):
    pipeline.submit({"platform": "test", "title": "Incepcja", "rating": 8.0})
    pipeline.submit(bad_update)
    pipeline.submit({"platform": "test", "title": "Breaking Bad", "rating": 9.5})
    pipeline.shutdown()
    stats = pipeline.stats()
    assert stats["bledy"] == 1
    assert stats["przetworzono"] == 2 and stats["zapisano"] == 2
    assert count_rows(tmp_path / "test.db") == 2
    errors = [alert for alert in pipeline.drain_alerts() if alert.startswith("[BŁĄD]")]
    assert len(errors) == 1 and message in errors[0]
    assert errors[0].split()[1] == "#1" and errors[0].endswith("błędów do tej pory: 1")

#mm
def test_wygaszenie_wszystkich_watkow(pipeline):
    assert pipeline.threads_alive() == 4, "2 producentów + konsument + wątek zapisujący"
    started = time.perf_counter()
    pipeline.shutdown()
    assert time.perf_counter() - started < 2.0
    assert pipeline.threads_alive() == 0

#mm
def test_pelna_kolejka_odrzuca():
    full = RatingPipeline(":memory:", TITLES, queue_size=1)
    assert full.submit({"platform": "test", "title": "Incepcja", "rating": 7.0})
    assert not full.submit({"platform": "test", "title": "Incepcja", "rating": 7.0}), "Pełna kolejka – queue.Full po 0.5 s"
    assert full.stats()["odrzucono"] == 1

#jo
def test_przepelnienie_kolejki_rzuca_queue_full():
    """Potoku nie uruchamiamy, więc nikt nie zabiera z kolejki: 200 ocen się mieści, 201. rzuca wyjątek."""
    full = RatingPipeline(":memory:", TITLES)
    update = {"platform": "test", "title": "Incepcja", "rating": 7.0}
    for _ in range(200):
        full._updates.put_nowait(update)
    assert full.queue_size() == 200
    with pytest.raises(queue.Full):
        full._updates.put_nowait(update)
    assert full.queue_size() == 200, "Odrzucona ocena nie może trafić do kolejki"
    full._updates.get_nowait()
    full._updates.put_nowait(update)
    assert full.queue_size() == 200, "Po zwolnieniu miejsca kolejka znowu przyjmuje"

#jo (edit:mm)
def test_wysylka_na_serwer_po_kazdej_paczce(tmp_path):
    server = MagicMock(side_effect=len)
    rating_pipeline = RatingPipeline(tmp_path / "test.db", TITLES, interval=60.0, batch_size=4, flush_every=0.05, on_saved=server)
    rating_pipeline.start()
    for number in range(10):
        rating_pipeline.submit({"platform": "test", "title": "Gladiator", "rating": 6 + number % 4})
    rating_pipeline.shutdown()
    sent_rows = [row for call in server.call_args_list for row in call.args[0]]
    assert len(sent_rows) == 10 and rating_pipeline.stats()["na_serwer"] == 10, "Każdy zapisany wiersz idzie też na serwer"
    assert rating_pipeline.latest_ratings(tmp_path / "test.db")[0]["title"] == "Gladiator"

#jo (edit:mm)
def test_blad_serwera_nie_zabija_watku_zapisujacego(tmp_path):
    server = MagicMock(side_effect=ConnectionError("serwer nie odpowiada"))
    rating_pipeline = RatingPipeline(tmp_path / "test.db", TITLES, interval=60.0, flush_every=0.05, on_saved=server)
    rating_pipeline.start()
    rating_pipeline.submit({"platform": "test", "title": "Incepcja", "rating": 7.0})
    rating_pipeline.shutdown()
    stats = rating_pipeline.stats()
    assert stats["zapisano"] == 1 and stats["bledy_serwera"] == 1
    server.assert_called_once()

#mm
def wait_until(condition, timeout: float = 3.0) -> bool:
    deadline = time.perf_counter() + timeout
    while time.perf_counter() < deadline:
        if condition():
            return True
        time.sleep(0.01)
    return False

#mm
def test_zasypanie_zapycha_kolejke_i_nic_nie_ginie(pipeline, tmp_path):
    assert pipeline.flood(30, work_delay=0.02)
    assert wait_until(lambda: pipeline.queue_size() == 5), "Wolniejszy konsument – kolejka powinna dojść do limitu 5"
    assert not pipeline.flood(10), "Drugie zasypywanie w trakcie pierwszego jest odrzucane"
    assert wait_until(lambda: not pipeline.flooding(), timeout=5.0)
    pipeline.shutdown()
    stats = pipeline.stats()
    assert stats["wyprodukowano"] == 30
    assert stats["zapisano"] == 30, "Nawet przy zapchanej kolejce przy zamknięciu nic nie ginie"
    assert count_rows(tmp_path / "test.db") == 30
    assert pipeline.threads_alive() == 0

#mm
def test_bardzo_wolny_konsument_powoduje_queue_full(tmp_path):
    slow = RatingPipeline(tmp_path / "test.db", TITLES, interval=60.0, queue_size=1, flush_every=0.05)
    slow.start()
    slow.flood(6, work_delay=0.8)
    assert wait_until(lambda: slow.stats()["odrzucono"] >= 1), "Producent czeka 0.5 s, konsument 0.8 s – musi być queue.Full"
    slow.shutdown()
    stats = slow.stats()
    assert stats["wyprodukowano"] == stats["przetworzono"] + stats["bledy"]
    assert stats["zapisano"] == stats["przetworzono"]
    assert any("kolejka potoku pełna" in alert for alert in slow.drain_alerts())

#mm
@pytest.mark.parametrize("limit", [1, 5, 200])
def test_sprawdzenie_przepelnienia_wykrywa_blad(limit):
    checked = RatingPipeline(":memory:", TITLES, queue_size=limit)
    assert checked.check_overflow() == (limit, True)
    assert checked.queue_size() == 0, "Sprawdzenie nie może nic dołożyć do prawdziwej kolejki"

#mm
def test_sprawdzenie_przepelnienia_bez_limitu():
    """queue_size=0 to kolejka bez limitu – queue.Full nie wystąpi i sprawdzenie musi to pokazać."""
    assert RatingPipeline(":memory:", TITLES, queue_size=0).check_overflow() == (1, False)
