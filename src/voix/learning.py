"""Learning names the user approved: typed, chosen from the guesses or accepted with Enter."""

import re
from collections.abc import Callable

from voix.language import variants
from voix.recognition import Vocabulary
from voix.storage import Storage
from voix.tables import Key, Table


class Learning:
    """Keeps one ordinary glossary list per name column. Values nobody looked at teach nothing."""

    def __init__(self, storage: Storage, table: Table, vocabulary: Callable[[str], Vocabulary]) -> None:
        self._storage, self._table, self._vocabulary = storage, table, vocabulary
        self._taught = storage.taught(table.id)  # Lists, words and cells, also of earlier sessions.

    def approve(self, key: Key) -> bool:
        """Learn the words the column does not know yet. Returns whether its list changed."""
        column, cell = self._table.column(key[1]), self._table.cell(key)
        if column.kind != "name" or cell is None or cell.marked:
            return False
        words = [word for word in re.findall(r"\w+", cell.text) if re.fullmatch("[А-Яа-яЁёІіѢѣѲѳѴѵ]{2,}", word)]
        vocabulary = self._vocabulary(column.id)
        new = [word for word in dict.fromkeys(words) if not vocabulary.knows(word)]
        known = [word for word in dict.fromkeys(words) if word not in new]
        for glossary, word in self._storage.learn(self._list(column.label), new, known, key):
            self._taught.add((glossary, word, key))
        return bool(new)

    def forget_corrected(self) -> bool:
        """Drop words whose cells were undone or changed, such as typing mistakes. Deletions change nothing."""
        dropped = False
        for entry in [(g, word, key) for g, word, key in self._taught if self._withdrawn(key, word)]:
            self._taught.remove(entry)
            dropped |= self._storage.withdraw(*entry)
        return dropped

    def _withdrawn(self, key: Key, word: str) -> bool:
        if not self._table.revision(key):  # Its row or column was deleted, or the cell was not touched since the start.
            return False
        cell = self._table.cell(key)
        return cell is None or cell.marked or word not in re.findall(r"\w+", cell.text)

    def _list(self, label: str) -> str:
        """The list may have been made in another interface language."""
        names = [name % label for name in variants("Approved: %s")]
        known = {glossary.name for glossary in self._storage.glossaries()}
        return next((name for name in names if name in known), names[0])
