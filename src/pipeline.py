#jo
import queue
import sqlite3
import threading
import time
from datetime import datetime
from pathlib import Path

#mm
from worker import CatalogSyncWorker

#jo
_STOP = object()

#jo
DDL_RATING_UPDATES = """
CREATE TABLE IF NOT EXISTS rating_updates (
    update_id INTEGER PRIMARY KEY AUTOINCREMENT,
    media_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    platform TEXT NOT NULL,
    rating REAL NOT NULL CHECK (rating BETWEEN 1.0 AND 10.0),
    created_at TEXT NOT NULL
);
"""

#jo
class BatchDbWriter:
    """Jedyny wątek, który pisze do bazy: zbiera wiersze z kolejki i zapisuje je paczkami."""

    def __init__(self, db_path: str | Path, batch_size: int = 10, flush_every: float = 0.5, on_saved=None) -> None:
        self._db_path = str(db_path)
        self._on_saved = on_saved
        self._sent = 0
        self._send_errors = 0
        self._batch_size = batch_size
        self._flush_every = flush_every
        self._inbox: queue.Queue = queue.Queue()
        self._saved = 0
        self._lock = threading.Lock()
        self._thread = threading.Thread(target=self._run, name="db-writer", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def submit(self, row: tuple) -> None:
        """Wiersz (media_id, title, platform, rating) do zapisania – wątek zapisze go w najbliższej paczce."""
        self._inbox.put(row)

    def stop(self) -> None:
        """Wartownik na koniec kolejki: wątek najpierw zapisze wszystko, co przed nim, potem się zakończy."""
        self._inbox.put(_STOP)
        if self._thread.is_alive():
            self._thread.join(timeout=5.0)

    def is_alive(self) -> bool:
        return self._thread.is_alive()

    def saved_count(self) -> int:
        with self._lock:
            return self._saved

    def sent_count(self) -> tuple[int, int]:
        """Ile wierszy wysłano dalej (np. na serwer) i ile wysyłek się nie udało."""
        with self._lock:
            return self._sent, self._send_errors

    def _run(self) -> None:
        # Połączenie powstaje TU, w wątku, który jako jedyny z niego korzysta.
        conn = sqlite3.connect(self._db_path, timeout=5.0)
        try:
            with conn:
                conn.execute(DDL_RATING_UPDATES)
            batch: list[tuple] = []
            while True:
                try:
                    item = self._inbox.get(timeout=self._flush_every)
                except queue.Empty:
                    item = None
                if item is _STOP:
                    break
                if item is not None:
                    batch.append(item)
                if batch and (item is None or len(batch) >= self._batch_size):
                    self._flush(conn, batch)
            self._flush(conn, batch)
        finally:
            conn.close()

    def _flush(self, conn: sqlite3.Connection, batch: list[tuple]) -> None:
        """Jedna transakcja na całą paczkę zamiast osobnego COMMIT na każdy wiersz."""
        if not batch:
            return
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with conn:
            conn.executemany(
                "INSERT INTO rating_updates (media_id, title, platform, rating, created_at) VALUES (?, ?, ?, ?, ?);",
                [(*row, created_at) for row in batch],
            )
        with self._lock:
            self._saved += len(batch)
        self._send(list(batch))
        batch.clear()

    def _send(self, rows: list[tuple]) -> None:
        """Po zapisie paczki przekazuje ją dalej (main.py wysyła oceny na serwer). Błąd wysyłki nie zabija wątku."""
        if self._on_saved is None:
            return
        try:
            sent = self._on_saved(rows)
        except Exception:
            with self._lock:
                self._send_errors += 1
            return
        with self._lock:
            self._sent += sent

#mm
class RatingUpdater:
    """Konsument: sprawdza każdą aktualizację oceny i przekazuje poprawne do wątku zapisującego."""

    def __init__(self, inbox: queue.Queue, known_titles: dict[str, int], writer: BatchDbWriter, name: str = "rating-updater") -> None:
        self._inbox = inbox
        self._known: dict[str, int] = dict(known_titles)
        self._writer = writer
        self._alerts: queue.Queue[str] = queue.Queue(maxsize=100)
        self._processed = 0
        self._errors = 0
        self._work_delay = 0.0
        self._lock = threading.Lock()
        self._thread = threading.Thread(target=self._run, name=name, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def join(self, timeout: float = 2.0) -> None:
        self._thread.join(timeout=timeout)

    def is_alive(self) -> bool:
        return self._thread.is_alive()

    def set_known_titles(self, known_titles: dict[str, int]) -> None:
        with self._lock:
            self._known = dict(known_titles)

    #jo
    def set_work_delay(self, seconds: float) -> None:
        """Symulacja cięższej pracy: konsument „myśli” tyle sekund nad każdą oceną."""
        with self._lock:
            self._work_delay = seconds

    #jo
    def work_delay(self) -> float:
        with self._lock:
            return self._work_delay

    def processed_count(self) -> int:
        with self._lock:
            return self._processed

    def errors_count(self) -> int:
        with self._lock:
            return self._errors

    def drain_alerts(self) -> list[str]:
        items: list[str] = []
        while True:
            try:
                items.append(self._alerts.get_nowait())
            except queue.Empty:
                break
        return items

    def _check(self, update: dict) -> tuple:
        """Zwraca wiersz do zapisu albo rzuca wyjątek, gdy aktualizacja jest błędna."""
        with self._lock:
            media_id = self._known.get(update["title"])
        if media_id is None:
            raise ValueError(f"nieznany tytuł {update['title']!r}")
        rating = float(update["rating"])
        if not 1.0 <= rating <= 10.0:
            raise ValueError(f"ocena {rating} spoza skali 1-10")
        return (media_id, update["title"], update["platform"], rating)

    def _run(self) -> None:
        while True:
            item = self._inbox.get()
            try:
                if item is _STOP:
                    break
                delay = self.work_delay()
                if delay > 0:
                    time.sleep(delay)
                self._writer.submit(self._check(item))
                with self._lock:
                    self._processed += 1
            except Exception as error:
                # błąd jednej aktualizacji, a nie całego wątku – konsument działa dalej
                with self._lock:
                    self._errors += 1
                    number = self._errors
                try:
                    self._alerts.put_nowait(f"[BŁĄD] #{number} {item!r}: {error} | błędów do tej pory: {number}")
                except queue.Full:
                    pass
            finally:
                self._inbox.task_done()

#mm
PLATFORMS = ("Netflix", "Max")

#mm
class RatingPipeline:
    """Cały potok: 2 producenci (platformy VOD) -> kolejka -> RatingUpdater -> wątek zapisujący -> rating_updates."""

    def __init__(
        self,
        db_path: str | Path,
        known_titles: dict[str, int],
        interval: float = 20.0,
        queue_size: int = 200,
        batch_size: int = 10,
        flush_every: float = 0.5,
        on_saved=None,
    ) -> None:
        self._updates: queue.Queue = queue.Queue(maxsize=queue_size)
        self._writer = BatchDbWriter(db_path, batch_size=batch_size, flush_every=flush_every, on_saved=on_saved)
        self._updater = RatingUpdater(self._updates, known_titles, self._writer)
        self._producers = [
            CatalogSyncWorker(list(known_titles), interval=interval, platform=platform, sink=self._updates)
            for platform in PLATFORMS
        ]
        self._submitted = 0
        self._rejected = 0
        self._lock = threading.Lock()
        self._flood_stop = threading.Event()
        self._flood_thread: threading.Thread | None = None

    def start(self) -> None:
        """Uruchamiamy od ujścia do źródła: najpierw zapis, potem konsument, na końcu producenci."""
        self._writer.start()
        self._updater.start()
        for producer in self._producers:
            producer.start()

    def submit(self, update: dict) -> bool:
        """Ręczny producent (np. testy): czeka najwyżej 0.5 s na miejsce w kolejce, potem odrzuca."""
        try:
            self._updates.put(update, timeout=0.5)
        except queue.Full:
            with self._lock:
                self._rejected += 1
            return False
        with self._lock:
            self._submitted += 1
        return True

    #jo
    def flood(self, count: int, work_delay: float = 0.0) -> bool:
        """Test obciążenia: osobny wątek każe producentom wygenerować `count` ocen jedna po drugiej,
        a konsument pracuje `work_delay` s nad każdą – kolejka się zapycha, a nadmiar dostaje queue.Full."""
        if self._flood_thread is not None and self._flood_thread.is_alive():
            return False
        self._updater.set_work_delay(work_delay)
        self._flood_stop.clear()
        self._flood_thread = threading.Thread(target=self._flood_run, args=(count,), name="flood", daemon=True)
        self._flood_thread.start()
        return True

    #jo
    def _flood_run(self, count: int) -> None:
        for number in range(count):
            if self._flood_stop.is_set():
                break
            self._producers[number % len(self._producers)].sync_once()

    #jo
    def flooding(self) -> bool:
        return self._flood_thread is not None and self._flood_thread.is_alive()

    #mm
    def check_overflow(self) -> tuple[int, bool]:
        """Sprawdza, czy przepełnienie kolejki naprawdę kończy się błędem queue.Full.
        Zapychamy osobną kolejkę z takim samym limitem, więc prawdziwe oceny i serwer są bezpieczne.
        Zwraca: ile elementów się zmieściło i czy błąd wystąpił."""
        limit = self._updates.maxsize
        test_queue: queue.Queue = queue.Queue(maxsize=limit)
        for number in range(limit + 1):
            try:
                test_queue.put_nowait(number)
            except queue.Full:
                return test_queue.qsize(), True
        return test_queue.qsize(), False

    #jo
    def queue_size(self) -> int:
        return self._updates.qsize()

    def set_titles(self, known_titles: dict[str, int]) -> None:
        self._updater.set_known_titles(known_titles)
        for producer in self._producers:
            producer.set_titles(list(known_titles))

    def shutdown(self) -> None:
        """Zamykamy od źródła do ujścia, więc nic się nie gubi."""
        self._flood_stop.set()
        if self._flood_thread is not None:
            self._flood_thread.join(timeout=2.0)
        self._updater.set_work_delay(0.0)
        for producer in self._producers:
            producer.stop()
        self._updates.put(_STOP)
        self._updater.join(timeout=5.0)
        self._writer.stop()

    def threads_alive(self) -> int:
        workers = [*self._producers, self._updater, self._writer]
        return sum(1 for worker in workers if worker.is_alive())

    def stats(self) -> dict:
        """Bilans potoku: ile wyprodukowano, ile przetworzono, ile błędów i ile zapisano w bazie."""
        produced = sum(p.updates_count() - p.dropped_count() for p in self._producers)
        with self._lock:
            produced += self._submitted
            rejected = self._rejected + sum(p.dropped_count() for p in self._producers)
        return {
            "wyprodukowano": produced,
            "przetworzono": self._updater.processed_count(),
            "bledy": self._updater.errors_count(),
            "zapisano": self._writer.saved_count(),
            "odrzucono": rejected,
            "na_serwer": self._writer.sent_count()[0],
            "bledy_serwera": self._writer.sent_count()[1],
        }

    #jo
    def rows_in_db(self, db_path: str | Path) -> int:
        """Bilans w bazie: czytamy WŁASNYM połączeniem (nie pożyczamy połączenia wątku zapisującego)."""
        conn = sqlite3.connect(str(db_path), timeout=5.0)
        try:
            conn.execute(DDL_RATING_UPDATES)
            return conn.execute("SELECT COUNT(*) FROM rating_updates;").fetchone()[0]
        finally:
            conn.close()

    #jo
    def latest_ratings(self, db_path: str | Path) -> list[dict]:
        """Ostatnia średnia ocen widzów dla każdego tytułu (najnowszy wiersz z rating_updates), własnym połączeniem."""
        conn = sqlite3.connect(str(db_path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute(DDL_RATING_UPDATES)
            rows = conn.execute(
                "SELECT title, platform, rating, created_at FROM rating_updates "
                "WHERE update_id IN (SELECT MAX(update_id) FROM rating_updates GROUP BY media_id) "
                "ORDER BY title;"
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def drain_alerts(self) -> list[str]:
        alerts: list[str] = []
        for producer in self._producers:
            alerts.extend(producer.drain_alerts())
        alerts.extend(self._updater.drain_alerts())
        return alerts
