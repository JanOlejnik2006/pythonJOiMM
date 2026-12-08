#jo
import queue
import sqlite3
import threading
from datetime import datetime
from pathlib import Path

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

    def __init__(self, db_path: str | Path, batch_size: int = 10, flush_every: float = 0.5) -> None:
        self._db_path = str(db_path)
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
        batch.clear()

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
