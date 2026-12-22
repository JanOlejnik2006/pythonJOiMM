#jo
from services import TYPE_LABELS, normalize_text

#jo
def media_tags(item: dict) -> set[str]:
    """Tagi pozycji: gatunki (mogą być po przecinku), platforma i rodzaj (film/serial)."""
    kind = TYPE_LABELS.get(item.get("type"), "Film")
    tags = item["genre"].split(",") + [item["platform"], kind]
    return {normalize_text(tag).strip() for tag in tags if tag.strip()}

#jo
class TagIndex:
    """Indeks odwrócony: tag -> zbiór pozycji, które go mają. Budujemy go raz, potem szukanie nie skanuje listy."""

    def __init__(self, items: list) -> None:
        self._items = list(items)
        self._index: dict[str, set[int]] = {}
        for position, item in enumerate(self._items):
            for tag in media_tags(item):
                self._index.setdefault(tag, set()).add(position)

    def tags(self) -> list[str]:
        return sorted(self._index)

    def search(self, tags: list[str]) -> list:
        """Pozycje, które mają WSZYSTKIE podane tagi (część wspólna zbiorów), w kolejności z listy."""
        wanted = {normalize_text(tag).strip() for tag in tags if tag.strip()}
        if not wanted:
            return []
        found = set.intersection(*(self._index.get(tag, set()) for tag in wanted))
        return [self._items[position] for position in sorted(found)]
