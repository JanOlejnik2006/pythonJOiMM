#jo
import pytest
from database import WatchlistRepository, get_connection
from models import Movie, Series, Watchlist

#jo
@pytest.fixture
def repo(tmp_path):
    """Świeża baza SQLite w katalogu tymczasowym dla każdego testu; po teście zamykamy połączenie."""
    repository = WatchlistRepository(get_connection(tmp_path / "test.db"))
    yield repository
    repository._conn.close()

#jo
@pytest.fixture
def watchlist() -> Watchlist:
    """Watchlista z jednym filmem (obejrzanym) i jednym serialem (nieobejrzanym)."""
    return Watchlist("Do obejrzenia", [
        Movie(1, "Incepcja", "Sci-Fi", "Netflix", 148, "2010-07-16", True, 9.0, "Christopher Nolan"),
        Series(2, "Breaking Bad", "Dramat", "Netflix", 5, 12, 47, "2008-01-20"),
    ])
