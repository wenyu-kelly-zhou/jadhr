"""Data models shared by every jadhr module.

Clients produce :class:`Entry` and :class:`Sentence` objects,
:class:`CardBuilder` combines them into :class:`Card` objects, and
the export functions read only :meth:`Card.to_dict`.
"""

from dataclasses import dataclass, field

CARD_FIELDS = [
    "query", "vocalized", "pos", "definitions", "root",
    "sentence_ar", "sentence_en", "sentence_url", "tags",
]


@dataclass
class Entry:
    """One Wiktionary entry: one reading and one part of speech.

    Parameters
    ----------
    query : str
        The word as the user typed it.
    vocalized : str
        The headword with diacritics, as given by Wiktionary.
    bare : str
        ``vocalized`` with diacritics removed.
    pos : str
        Part of speech, e.g. ``"noun"`` or ``"verb"``.
    definitions : list of str, optional
        One item per definition line.
    root : tuple of str or None, optional
        Root letters, e.g. ``("ك", "ت", "ب")``. ``None`` if the word has no root.
    """
    query: str
    vocalized: str
    bare: str
    pos: str
    definitions: list[str] = field(default_factory=list)
    root: tuple[str, ...] | None = None


@dataclass
class Sentence:
    """One Tatoeba example sentence with its English translation.

    Parameters
    ----------
    id : int
        Tatoeba sentence ID.
    arabic : str
        Arabic sentence.
    english : str
        English translation of the Arabic sentence.
    """

    id: int
    arabic: str
    english: str

    @property
    def url(self) -> str:
        """Link to this sentence on Tatoeba."""
        return f"https://tatoeba.org/en/sentences/show/{self.id}"


@dataclass
class Card:
    """One flashcard: an entry and at most one example sentence.

    Parameters
    ----------
    entry : Entry
        The Wiktionary entry.
    sentence : Sentence or None, optional
        The Tatoeba example sentence. ``None`` if no sentence is available.
    word_audio : str or None, optional
        Local path of the audio file from cloud TTS. None by default (Anki's built-in TTS)
    sentence_audio : str or None, optional
        Local path of the audio file from cloud TTS. None by default (Anki's built-in TTS)
    """
    entry: Entry
    sentence: Sentence | None = None
    word_audio: str | None = None
    sentence_audio: str | None = None

    def to_dict(self) -> dict[str, str]:
        """Flatten the card into one row for CSV and Anki export.

        Returns
        -------
        dict of str to str
            Keys ``query``, ``vocalized``, ``pos``, ``definitions``, ``root``,
            ``sentence_ar``, ``sentence_en``, ``sentence_url`` and ``tags``.
            Missing values (no root, no example sentence) are empty strings.
        """
        entry = self.entry
        root = " ".join(entry.root) if entry.root else ""
        tag = f"root::{'-'.join(entry.root)}" if entry.root else ""

        if self.sentence is None:
            sentence_ar = sentence_en = sentence_url = ""
        else:
            sentence_ar = self.sentence.arabic
            sentence_en = self.sentence.english
            sentence_url = self.sentence.url

        return {
            "query": entry.query,
            "vocalized": entry.vocalized,
            "pos": entry.pos,
            "definitions": "; ".join(entry.definitions),
            "root": root,
            "sentence_ar": sentence_ar,
            "sentence_en": sentence_en,
            "sentence_url": sentence_url,
            "tags": tag,
        }
