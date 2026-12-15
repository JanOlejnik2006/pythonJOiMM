#jo
import pytest
from services import weighted_rating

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
