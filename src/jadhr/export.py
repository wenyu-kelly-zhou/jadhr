"""Export flashcards to files that Anki and spreadsheets can open."""

import csv
from pathlib import Path

from jadhr.models import CARD_FIELDS, Card


def to_csv(cards: list[Card], path: str | Path) -> Path:
    """Write cards to a CSV file, one row per card.

    Parameters
    ----------
    cards : list of Card
        Cards to export, e.g. from :meth:`CardBuilder.build`.
    path : str or pathlib.Path
        Where to write the file.

    Returns
    -------
    pathlib.Path
        The path of the written file.

    Examples
    --------
    >>> to_csv(cards, "arabic_cards.csv")
    """
    path = Path(path)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CARD_FIELDS)
        writer.writeheader()
        for card in cards:
            writer.writerow(card.to_dict())
    return path
