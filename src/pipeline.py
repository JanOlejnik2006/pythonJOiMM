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
