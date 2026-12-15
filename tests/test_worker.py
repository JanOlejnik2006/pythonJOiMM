#mm
import threading
import time
import pytest
from worker import CatalogSyncWorker

#mm
TITLES = ["Incepcja", "Gladiator", "Breaking Bad"]

#mm
def wait_until(condition, timeout: float = 2.0) -> bool:
    """Czeka, aż warunek będzie spełniony (zamiast ślepego sleep na stały czas)."""
    deadline = time.perf_counter() + timeout
    while time.perf_counter() < deadline:
        if condition():
            return True
        time.sleep(0.01)
    return False

#mm
@pytest.fixture
def worker():
    """Wątek z krótkim interwałem; po teście zawsze go zatrzymujemy (kod po yield działa jak finally)."""
    sync = CatalogSyncWorker(TITLES, interval=0.02, seed=1)
    yield sync
    sync.stop()

#mm
def test_start_i_aktywnosc_watku(worker):
    assert not worker.is_alive()
    worker.start()
    assert worker.is_alive()
    worker.stop()
    assert not worker.is_alive()

#mm
def test_praca_w_tle_i_kolejka(worker):
    worker.start()
    assert wait_until(lambda: worker.updates_count() >= 3), "Wątek powinien zrobić co najmniej 3 aktualizacje"
    worker.stop()
    alerts = worker.drain_alerts()
    assert len(alerts) == worker.updates_count()
    assert all(alert.startswith("[SYNC] ") for alert in alerts)
    assert all(any(title in alert for title in TITLES) for alert in alerts)
    assert worker.drain_alerts() == []
    assert set(worker.last_ratings()) <= set(TITLES)

#mm
def test_lock_brak_wyscigu():
    sync = CatalogSyncWorker(TITLES, seed=1)
    threads = [threading.Thread(target=lambda: [sync.sync_once() for _ in range(500)]) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sync.updates_count() == 8 * 500, "Lock powinien chronić licznik przed utratą aktualizacji"

#mm
def test_natychmiastowe_zatrzymanie():
    sync = CatalogSyncWorker(TITLES, interval=5.0)
    sync.start()
    started = time.perf_counter()
    sync.stop()
    assert time.perf_counter() - started < 0.5
    assert not sync.is_alive()

#mm
def test_odswiezenie_listy_i_limit_kolejki():
    sync = CatalogSyncWorker([], seed=1)
    assert sync.sync_once() is None, "Pusta watchlista – nie ma czego aktualizować"
    sync.set_titles(["Shrek"])
    assert sync.sync_once() == sync.drain_alerts()[0]
    assert list(sync.last_ratings()) == ["Shrek"]
    for _ in range(250):
        sync.sync_once()
    assert len(sync.drain_alerts()) == 100, "Kolejka ma limit 100, żeby powiadomienia nie zalały programu"
    assert sync.updates_count() == 251
