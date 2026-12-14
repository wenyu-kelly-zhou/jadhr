"""Export flashcards to files that Anki and spreadsheets can open."""

import csv
import hashlib
import html
from pathlib import Path

import genanki

from jadhr.models import CARD_FIELDS, Card


MODEL_ID_TTS = 1607392319
MODEL_ID_NO_TTS = 1607392320
TTS_LANG = "ar_001"
APKG_FIELDS = ["vocalized"] + [f for f in CARD_FIELDS if f not in ("vocalized", "tags")]
CSS = """
.card { font-family: sans-serif; font-size: 20px; text-align: center; }
.ar { direction: rtl; font-size: 40px; }
"""


def _make_model(tts: bool) -> genanki.Model:
    """Make the Anki note type for jadhr cards.

    Parameters
    ----------
    tts : bool
        Add Anki's built-in TTS to the front template.

    Returns
    -------
    genanki.Model
        Note type for jadhr cards.
    """
    model_id = MODEL_ID_TTS if tts else MODEL_ID_NO_TTS
    name = "Jadhr Arabic (TTS)" if tts else "Jadhr Arabic"
    fields = [{"name": f} for f in APKG_FIELDS]

    qfmt = '<div class="ar">{{vocalized}}</div>'
    if tts:
        qfmt += f"{{{{tts {TTS_LANG}:vocalized}}}}"

    afmt = """
    {{FrontSide}}<hr id="answer">
    <div>{{pos}}</div>
    <div>{{definitions}}</div>
    <div class="ar">{{root}}</div>
    {{#sentence_ar}}
        <div class="ar">{{sentence_ar}}</div>
        <div>{{sentence_en}}</div>
    {{/sentence_ar}}
    """
    return genanki.Model(
        model_id,
        name,
        fields,
        templates=[
            {
                "name": "Arabic → Definition",
                "qfmt": qfmt,
                "afmt": afmt,
            }
        ],
        css=CSS,
    )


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


def to_apkg(
    cards: list[Card],
    path: str | Path,
    deck_name: str = "jadhr Arabic vocabulary",
    tts: bool = True,
) -> Path:
    """Write cards to a .apkg file.

    Parameters
    ----------
    cards : list of Card
        Cards to export, e.g. from :meth:`CardBuilder.build`.
    path : str or pathlib.Path
        Where to write the file.
    deck_name : str, optional
        Name of the deck.
    tts : bool, optional
        Add Anki's built-in text-to-speech to the front of each card.
        Needs Anki 2.1.20 or later

    Returns
    -------
    pathlib.Path
        The path of the written file.

    Examples
    --------
    >>> to_apkg(cards, "arabic_cards.apkg")
    """
    path = Path(path)
    deck_id = int(hashlib.sha1(deck_name.encode("utf-8")).hexdigest()[:8], 16)
    deck = genanki.Deck(deck_id, deck_name)
    model = _make_model(tts)
    for card in cards:
        row = card.to_dict()
        fields = [html.escape(row[f]) for f in APKG_FIELDS]
        tags = [row["tags"]] if row["tags"] else []
        guid = genanki.guid_for(row["vocalized"], row["pos"], row["definitions"])
        deck.add_note(genanki.Note(model=model, fields=fields, tags=tags, guid=guid))

    genanki.Package(deck).write_to_file(path)
    return path
