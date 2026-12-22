#jo
import pytest
from tag_index import TagIndex, media_tags

#jo
@pytest.fixture
def items() -> list:
    return [
        {"id": 1, "type": "movie", "title": "Incepcja", "genre": "Sci-Fi, Akcja", "platform": "Netflix"},
        {"id": 2, "type": "series", "title": "Dark", "genre": "Sci-Fi", "platform": "Netflix"},
        {"id": 3, "type": "movie", "title": "Diuna", "genre": "Sci-Fi", "platform": "Max"},
        {"id": 4, "title": "Stary wpis bez typu", "genre": "Żużel", "platform": "CDA"},
    ]

#jo
@pytest.mark.parametrize(
    "tags, expected",
    [
        (["sci-fi"], [1, 2, 3]),
        (["SCI-FI", " netflix "], [1, 2]),
        (["sci-fi", "netflix", "film"], [1]),
        (["akcja"], [1]),
        (["zuzel"], [4]),
        (["sci-fi", "nie ma takiego"], []),
        (["", "  "], []),
    ],
    ids=["jeden_tag", "wielkosc_liter", "trzy_tagi", "drugi_gatunek", "bez_polskich_znakow", "nieznany_tag", "puste"],
)
def test_szukanie_po_tagach(items, tags, expected):
    assert [item["id"] for item in TagIndex(items).search(tags)] == expected

#jo
def test_lista_tagow_i_pusta_kolekcja(items):
    assert TagIndex(items).tags() == ["akcja", "cda", "film", "max", "netflix", "sci-fi", "serial", "zuzel"]
    assert media_tags(items[3]) == {"zuzel", "cda", "film"}
    assert TagIndex([]).search(["sci-fi"]) == []
