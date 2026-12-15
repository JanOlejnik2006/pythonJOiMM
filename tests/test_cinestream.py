#jo (edit:mm)
import pytest
from services import weighted_rating
from worker import CatalogSyncWorker

#jo
@pytest.mark.parametrize(
    "ratings, weights, expected",
    [
        ([8.0], [120], 8.0),
        ([8.0, 6.0], [1, 1], 7.0),
        ([9.0, 5.0], [148, 90], 7.49),
        ([10.0, 1.0, 5.5], [2820, 90, 0], 9.72),
        ([7.3, 7.3, 7.3], [1, 5, 9], 7.3),
    ],
    ids=["jeden_film", "rowne_wagi", "dluzszy_film_wazy_wiecej", "serial_vs_film_waga_zero", "te_same_oceny"],
)
def test_srednia_wazona_ocen(ratings, weights, expected):
    assert weighted_rating(ratings, weights) == pytest.approx(expected)

#jo
def test_srednia_wazona_pusta_lista():
    with pytest.raises(ValueError, match="Pusta lista"):
        weighted_rating([], [])

#jo
@pytest.mark.parametrize("bad_rating", [0.5, 10.1, -3.0], ids=["ponizej_1", "powyzej_10", "ujemna"])
def test_srednia_wazona_ocena_spoza_skali(bad_rating):
    with pytest.raises(ValueError, match="spoza skali"):
        weighted_rating([8.0, bad_rating], [1, 1])

#jo
@pytest.mark.parametrize(
    "ratings, weights",
    [([8.0, 7.0], [1]), ([8.0], [0]), ([8.0, 7.0], [2, -1])],
    ids=["rozna_liczba_wag", "suma_wag_zero", "ujemna_waga"],
)
def test_srednia_wazona_bledne_wagi(ratings, weights):
    with pytest.raises(ValueError):
        weighted_rating(ratings, weights)

#mm
def test_srednia_wazona_z_watchlisty_w_bazie(repo, watchlist):
    """Fikstura repo daje świeżą bazę w tmp_path: zapis watchlisty, odczyt i średnia ważona czasem seansu."""
    watchlist.items[1].mark_watched(7.0)
    watchlist_id = repo.save_watchlist(watchlist)
    loaded = repo.load_watchlist(watchlist_id)
    rated = [media for media in loaded.items if media.rating is not None]
    result = weighted_rating([m.rating for m in rated], [m.runtime_minutes() for m in rated])
    assert result == pytest.approx((9.0 * 148 + 7.0 * 2820) / (148 + 2820), abs=0.01)
    assert repo.count_items(watchlist_id) == 2

#mm
def test_monkeypatch_losowania_w_catalogsyncworker(monkeypatch):
    """monkeypatch podmienia losowanie tytułu i oceny – wynik jest zawsze ten sam, a po teście wszystko wraca."""
    worker = CatalogSyncWorker(["Incepcja", "Gladiator"], platform="Netflix")
    monkeypatch.setattr(worker._random, "choice", lambda titles: "Gladiator")
    monkeypatch.setattr(worker._random, "uniform", lambda low, high: 9.44)
    message = worker.sync_once()
    assert message == "[SYNC Netflix] Gladiator: nowa średnia ocen widzów 9.4"
    assert worker.last_ratings() == {"Gladiator": 9.4}
