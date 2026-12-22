#mm (edit:jo)
import pytest
from manager import MediaCatalogManager
from models import MediaTitle, Movie, Series, media_from_dict

#mm (edit:jo)
@pytest.fixture
def catalog() -> MediaCatalogManager:
    return MediaCatalogManager([
        Movie(1, "Incepcja", "Sci-Fi", "Netflix", 148, "2010-07-16", True, 9.0, "Christopher Nolan"),
        Movie(2, "Gladiator", "Historyczny", "Max", 155, "2000-05-05"),
        Series(3, "Breaking Bad", "Dramat", "Netflix", 5, 12, 47, "2008-01-20", True, 9.5),
    ])

#mm (edit:jo)
def test_klasa_bazowa_jest_abstrakcyjna():
    with pytest.raises(TypeError):
        MediaTitle(1, "Coś", "Dramat", "Netflix")

#mm (edit:jo)
def test_polimorfizm_czasu_i_wagi():
    movie = Movie(1, "Incepcja", "Sci-Fi", "Netflix", 120)
    series = Series(2, "Serial", "Dramat", "Max", 2, 10, 30)
    assert movie.runtime_minutes() == 120
    assert series.runtime_minutes() == 600
    assert movie.calculate_playback_weight() == pytest.approx(2.0)
    assert series.calculate_playback_weight() == pytest.approx(11.67)
    assert [media.kind_label() for media in (movie, series)] == ["Film", "Serial"]

#mm (edit:jo)
def test_menedzer_sumy_i_raport(catalog):
    assert len(catalog) == 3
    assert catalog.total_runtime_minutes() == 148 + 155 + 2820
    assert catalog.total_runtime_hours() == pytest.approx(52.05)
    assert catalog.count_by_kind() == {"Film": 2, "Serial": 1}
    report = {row["platforma"]: row for row in catalog.platform_report()}
    assert report["Netflix"]["pozycji"] == 2
    assert report["Netflix"]["srednia_ocena"] == pytest.approx(9.25)
    assert report["Max"]["srednia_ocena"] is None
    assert catalog.next_id() == 4

#mm (edit:jo)
def test_dyskryminator_typu_round_trip(catalog):
    rows = catalog.as_dicts()
    assert [row["type"] for row in rows] == ["movie", "movie", "series"]
    restored = MediaCatalogManager.from_dicts(rows)
    assert [media.kind_label() for media in restored.items] == ["Film", "Film", "Serial"]
    assert restored.items == catalog.items

#mm (edit:jo)
def test_stare_i_bledne_dane():
    old = media_from_dict({"id": 7, "title": "Stary wpis", "duration": 100})
    assert old.kind_label() == "Film" and old.runtime_minutes() == 100
    with pytest.raises(ValueError, match="Nieznany typ"):
        media_from_dict({"id": 8, "title": "Gra", "type": "game"})
    with pytest.raises(ValueError):
        Series(9, "Pusty serial", "Dramat", "Netflix", 0, 10, 40)

#mm (edit:jo)
def test_menedzer_pilnuje_kolekcji(catalog):
    with pytest.raises(ValueError):
        catalog.add(Movie(1, "Duplikat", "Sci-Fi", "Netflix", 100))
    with pytest.raises(TypeError):
        catalog.add({"id": 10, "title": "Słownik"})
    empty = MediaCatalogManager()
    assert empty.total_runtime_hours() == 0.0
    assert empty.platform_report() == []
    assert empty.next_id() == 1

#mm (edit:jo)
def test_repr_i_str_w_podklasach():
    movie = Movie(1, "Incepcja", "Sci-Fi", "Netflix", 148, "2010-07-16", True, 9.0, "Christopher Nolan")
    series = Series(2, "Breaking Bad", "Dramat", "Netflix", 5, 12, 47, "2008-01-20", True, 9.5)
    for media in (movie, series):
        assert repr(eval(repr(media))) == repr(media)
    assert repr(movie).startswith("Movie(")
    assert repr(series).startswith("Series(")
    assert str(movie).endswith("| reż. Christopher Nolan")
    assert "5 sez. x 12 odc." in str(series)
    assert str(series).endswith("47 dni po 60 min")

#jo
def test_find_przez_slownik(catalog):
    assert catalog.find(2) is catalog.items[1]
    assert catalog.find(999) is None
    catalog.add(Movie(50, "Shrek", "Animacja", "Netflix", 90))
    assert catalog.find(50).title == "Shrek"
    assert catalog.next_id() == 51
    with pytest.raises(ValueError):
        catalog.add(Movie(50, "Duplikat", "Animacja", "Netflix", 90))
    assert len(catalog) == 4, "Odrzucony duplikat nie może trafić do kolekcji"
