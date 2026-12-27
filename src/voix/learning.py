"""Learning names the user approved: typed, chosen from the guesses or accepted with Enter."""

import re
from collections.abc import Callable

from voix.language import variants
from voix.recognition import Vocabulary
from voix.storage import Glossary, Storage
from voix.tables import Key, Table


class Learning:
    """Keeps one ordinary glossary list per name column. Values nobody looked at teach nothing."""

    def __init__(self, storage: Storage, table: Table, vocabulary: Callable[[str], Vocabulary]) -> None:
        self._storage, self._table, self._vocabulary = storage, table, vocabulary
        self._taught: dict[tuple[str, str], set[Key]] = {}  # Words new to a list, and the cells that taught them.

    def approve(self, key: Key) -> bool:
        """Learn the words the column does not know yet. Returns whether its list changed."""
        column, cell = self._table.column(key[1]), self._table.cell(key)
        if column.kind != "name" or cell is None or cell.marked:
            return False
        words = [word for word in re.findall(r"\w+", cell.text) if re.fullmatch("[А-Яа-яЁёІіѢѣѲѳѴѵ]{2,}", word)]
        for word in words:
            if cells := self._taught.get((column.label, word)):
                cells.add(key)
        vocabulary = self._vocabulary(column.id)
        new = [word for word in dict.fromkeys(words) if not vocabulary.knows(word)]
        if not new:
            return False
        name = self._list(column.label)
        self._storage.add_glossaries([(name, new)], self._project())
        glossary = next(glossary for glossary in self._lists() if glossary.name == name)
        self._storage.use_glossary(column.id, glossary.id, True)
        for word in new:
            self._taught[column.label, word] = {key}
        return True

    def forget_corrected(self) -> bool:
        """Drop words whose cells were undone or changed, such as typing mistakes. Deletions change nothing."""
        dropped = False
        for (label, word), cells in list(self._taught.items()):
            cells -= {key for key in cells if self._withdrawn(key, word)}
            if not cells:
                del self._taught[label, word]
                for glossary in self._lists():
                    if glossary.name == self._list(label):
                        self._storage.remove_term(glossary.id, word)
                        dropped = True
        return dropped

    def _withdrawn(self, key: Key, word: str) -> bool:
        if self._table.revision(key) is None:
            return False
        cell = self._table.cell(key)
        return cell is None or cell.marked or word not in re.findall(r"\w+", cell.text)

    def _project(self) -> str | None:
        return next((table.project for table in self._storage.tables() if table.id == self._table.id), None)

    def _lists(self) -> list[Glossary]:
        project = self._project()
        return [glossary for glossary in self._storage.glossaries() if glossary.project in (None, project)]

    def _list(self, label: str) -> str:
        """The list may have been made in another interface language."""
        names = [name % label for name in variants("Approved: %s")]
        known = {glossary.name for glossary in self._lists()}
        return next((name for name in names if name in known), names[0])
