#mm
import sys
import threading
import time
from pathlib import Path

#mm
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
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
def test_1_start_i_aktywnosc_watku():
    worker = CatalogSyncWorker(TITLES, interval=0.02, seed=1)
    assert not worker.is_alive()
    worker.start()
    try:
        assert worker.is_alive()
    finally:
        worker.stop()
    assert not worker.is_alive()

#mm
def test_2_praca_w_tle_i_kolejka():
    worker = CatalogSyncWorker(TITLES, interval=0.02, seed=1)
    worker.start()
    try:
        assert wait_until(lambda: worker.updates_count() >= 3), "Wątek powinien zrobić co najmniej 3 aktualizacje"
    finally:
        worker.stop()
    alerts = worker.drain_alerts()
    assert len(alerts) == worker.updates_count()
    assert all(alert.startswith("[SYNC] ") for alert in alerts)
    assert all(any(title in alert for title in TITLES) for alert in alerts)
    assert worker.drain_alerts() == []
    assert set(worker.last_ratings()) <= set(TITLES)

#mm
def test_3_lock_brak_wyscigu():
    worker = CatalogSyncWorker(TITLES, seed=1)
    threads = [threading.Thread(target=lambda: [worker.sync_once() for _ in range(500)]) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert worker.updates_count() == 8 * 500, "Lock powinien chronić licznik przed utratą aktualizacji"

#mm
def test_4_natychmiastowe_zatrzymanie():
    worker = CatalogSyncWorker(TITLES, interval=5.0)
    worker.start()
    started = time.perf_counter()
    worker.stop()
    elapsed = time.perf_counter() - started
    assert elapsed < 0.5, f"stop() trwał {elapsed:.3f} s, a powinien poniżej 0.5 s"
    assert not worker.is_alive()

#mm
def test_5_odswiezenie_listy_i_limit_kolejki():
    worker = CatalogSyncWorker([], seed=1)
    assert worker.sync_once() is None, "Pusta watchlista – nie ma czego aktualizować"
    worker.set_titles(["Shrek"])
    assert worker.sync_once() == worker.drain_alerts()[0]
    assert list(worker.last_ratings()) == ["Shrek"]
    for _ in range(250):
        worker.sync_once()
    assert len(worker.drain_alerts()) == 100, "Kolejka ma limit 100, żeby powiadomienia nie zalały programu"
    assert worker.updates_count() == 251

#mm
TESTS = [
    test_1_start_i_aktywnosc_watku,
    test_2_praca_w_tle_i_kolejka,
    test_3_lock_brak_wyscigu,
    test_4_natychmiastowe_zatrzymanie,
    test_5_odswiezenie_listy_i_limit_kolejki,
]

#mm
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

#mm
if __name__ == "__main__":
    main()
