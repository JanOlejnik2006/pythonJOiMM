#jo
import pytest
from models import MediaTitle, Movie, Series, Watchlist

#jo
@pytest.fixture
def movies() -> list:
    return [
        Movie(1, "Incepcja", "Sci-Fi", "Netflix", 148, "2010-07-16", True, 9.0),
        Movie(2, "Gladiator", "Historyczny", "Max", 155, "2000-05-05", True, 8.0),
        Movie(3, "Shrek", "Animacja", "Netflix", 90, "2001-05-18"),
    ]

#jo
def test_poprawne_tworzenie(movies):
    incepcja, gladiator, shrek = movies
    assert incepcja.title_id == 1 and incepcja.year == 2010 and incepcja.rating == 9.0
    assert shrek.is_watched is False and shrek.rating is None
    watchlist = Watchlist("Na weekend", movies)
    assert len(watchlist) == 3
    assert watchlist.total_minutes() == 393
    assert watchlist.total_runtime_hours() == pytest.approx(6.55)
    assert watchlist.average_rating() == pytest.approx(8.5)

#jo
def test_ocena_nieobejrzanego_filmu(movies):
    with pytest.raises(ValueError, match="nie jest obejrzany"):
        movies[2].rating = 8.0

#jo
@pytest.mark.parametrize("bad_rating", [0.5, 10.5, -1.0], ids=["ponizej_1", "powyzej_10", "ujemna"])
def test_ocena_spoza_skali(movies, bad_rating):
    shrek = movies[2]
    shrek.mark_watched(7.9)
    with pytest.raises(ValueError, match="zakresie"):
        shrek.rating = bad_rating

#jo
@pytest.mark.parametrize(
    "duration, release_date",
    [(-10, "-"), (0, "-"), (100, "16.07.2010")],
    ids=["ujemny_czas", "zerowy_czas", "zly_format_daty"],
)
def test_bledne_dane_filmu(duration, release_date):
    with pytest.raises(ValueError):
        Movie(4, "Zły film", "Dramat", "Max", duration, release_date)

#jo
def test_sortowanie_lt(movies):
    incepcja, gladiator, shrek = movies
    assert [movie.title for movie in sorted([shrek, gladiator, incepcja])] == ["Incepcja", "Gladiator", "Shrek"]
    assert incepcja < gladiator < shrek

#jo
def test_round_trip(movies):
    original = Watchlist("Na weekend", movies)
    restored = Watchlist.from_dict(original.to_dict())
    assert original == restored
    assert restored.items[0].rating == 9.0
    assert restored.items[2].is_watched is False

#jo
def test_duplikaty_i_typ(movies):
    watchlist = Watchlist()
    assert watchlist.add(movies[0]) is True
    assert watchlist.add(Movie(1, "Ten sam film", "Sci-Fi", "Netflix", 148)) is False
    assert len(watchlist) == 1
    with pytest.raises(TypeError):
        watchlist.add({"id": 2, "title": "Słownik"})

#jo
def test_niezmienne_id_i_slots(movies):
    incepcja = movies[0]
    with pytest.raises(AttributeError):
        incepcja.title_id = 99
    with pytest.raises(AttributeError):
        incepcja.nowe_pole = 1

#jo
@pytest.mark.parametrize(
    "seasons, episodes, minutes, per_day, expected",
    [(5, 12, 47, 60, 47), (5, 12, 47, 120, 24), (1, 1, 30, 60, 1)],
    ids=["breaking_bad_60", "breaking_bad_120", "krotki_serial"],
)
def test_dni_do_konca_serialu(seasons, episodes, minutes, per_day, expected):
    serial = Series(1, "Serial", "Dramat", "Netflix", seasons, episodes, minutes)
    assert serial.days_to_finish(per_day) == expected

#jo
def test_dni_do_konca_tylko_dla_seriali():
    serial = Series(1, "Breaking Bad", "Dramat", "Netflix", 5, 12, 47)
    movie = Movie(3, "Incepcja", "Sci-Fi", "Netflix", 148)
    assert not hasattr(movie, "days_to_finish")
    assert serial.table_note() == "  47 dni po 60 min"
    assert movie.table_note() == ""
    with pytest.raises(ValueError):
        serial.days_to_finish(0)
