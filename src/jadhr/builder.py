"""Build flashcards by combining Wiktionary entries and Tatoeba sentences."""

import pandas as pd

from jadhr.exceptions import NoArabicSectionError, WordNotFoundError
from jadhr.models import CARD_FIELDS, Card
from jadhr.normalize import strip_diacritics
from jadhr.tatoeba import TatoebaClient
from jadhr.wiktionary import WiktionaryClient


class CardBuilder:
    """Turn a list of Arabic words into flashcards.

    Parameters
    ----------
    wiktionary : WiktionaryClient or None, optional
        Client for dictionary entries. A new one is created if ``None``.
    tatoeba : TatoebaClient or None, optional
        Client for example sentences. A new one is created if ``None``.

    Attributes
    ----------
    skipped : dict of str to str
        Words from the last :meth:`build` that were skipped, with the reason.

    Examples
    --------
    >>> builder = CardBuilder()
    >>> cards = builder.build(["كتاب", "قلم"])
    >>> builder.skipped
    {}
    """

    def __init__(
        self,
        wiktionary: WiktionaryClient | None = None,
        tatoeba: TatoebaClient | None = None,
    ) -> None:
        self.wiktionary = wiktionary or WiktionaryClient()
        self.tatoeba = tatoeba or TatoebaClient()
        self.skipped: dict[str, str] = {}

    def build(self, words: list[str], pos: str | None = None) -> list[Card]:
        """Look up each word and make one card per dictionary entry.

        Parameters
        ----------
        words : list of str
            Arabic words, with or without diacritics.
        pos : str or None, optional
            Keep only entries with this part of speech, e.g. ``"noun"``.

        Returns
        -------
        list of Card
            One card per entry. Words that cannot be found are left out and
            listed in :attr:`skipped`.

        Raises
        ------
        RateLimitError, APIError
            If a request fails.
        """
        self.skipped = {}
        cards: list[Card] = []

        for word in words:
            word = word.strip()
            if not word:
                continue

            try:
                entries = self.wiktionary.lookup(word, pos=pos)
            except (WordNotFoundError, NoArabicSectionError) as e:
                self.skipped[word] = str(e)
                continue

            if not entries:
                self.skipped[word] = f"no entries for part of speech {pos!r}"
                continue

            sentences = self.tatoeba.search_sentences(
                strip_diacritics(word),
                max_results=len(entries),
            )

            for i, entry in enumerate(entries):
                sentence = sentences[i] if i < len(sentences) else None
                cards.append(Card(entry=entry, sentence=sentence))

        return cards

    def build_df(self, words: list[str], pos: str | None = None) -> pd.DataFrame:
        """Like :meth:`build`, but return a DataFrame with one row per card.

        Parameters
        ----------
        words : list of str
            Arabic words, with or without diacritics.
        pos : str or None, optional
            Keep only entries with this part of speech.

        Returns
        -------
        pandas.DataFrame
            One row per card, with the columns of :meth:`Card.to_dict`.
        """
        cards = self.build(words, pos=pos)
        return pd.DataFrame([card.to_dict() for card in cards], columns=CARD_FIELDS)
