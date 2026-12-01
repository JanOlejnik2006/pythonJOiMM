#jo
import queue
import random
import threading

#jo
class CatalogSyncWorker:
    """Wątek w tle: co jakiś czas symuluje nową średnią ocen widzów dla tytułu z watchlisty."""

    def __init__(self, titles: list[str], interval: float = 20.0, seed: int | None = None) -> None:
        self._titles: list[str] = list(titles)
        self._interval = interval
        self._random = random.Random(seed)
        self._alerts: queue.Queue[str] = queue.Queue(maxsize=100)
        self._updates = 0
        self._last_ratings: dict[str, float] = {}
        self._lock = threading.Lock()

    def sync_once(self) -> str | None:
        """Jedna aktualizacja: losuje tytuł i ocenę, zapisuje stan pod Lock, wrzuca powiadomienie do kolejki."""
        with self._lock:
            if not self._titles:
                return None
            title = self._random.choice(self._titles)
            rating = round(self._random.uniform(5.0, 10.0), 1)
            self._updates += 1
            self._last_ratings[title] = rating
        message = f"[SYNC] {title}: nowa średnia ocen widzów {rating}"
        try:
            self._alerts.put_nowait(message)
        except queue.Full:
            pass
        return message

    def set_titles(self, titles: list[str]) -> None:
        """Bezpieczna podmiana listy tytułów, które wątek odświeża."""
        with self._lock:
            self._titles = list(titles)

    def updates_count(self) -> int:
        with self._lock:
            return self._updates

    def last_ratings(self) -> dict[str, float]:
        """Kopia stanu – po wyjściu z metody nikt nie zmieni jej z innego wątku."""
        with self._lock:
            return dict(self._last_ratings)

    def drain_alerts(self) -> list[str]:
        """Zabiera z kolejki wszystkie czekające powiadomienia (bez czekania)."""
        items: list[str] = []
        while True:
            try:
                items.append(self._alerts.get_nowait())
            except queue.Empty:
                break
        return items
