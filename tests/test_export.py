import csv
import json
import sqlite3
import zipfile

from jadhr import Card, Entry, Sentence, to_apkg, to_csv
from jadhr.models import CARD_FIELDS


def _read_apkg(path, tmp_path):
    with zipfile.ZipFile(path) as z:
        z.extract("collection.anki2", tmp_path)
    con = sqlite3.connect(tmp_path / "collection.anki2")
    notes = con.execute("SELECT flds, tags, guid FROM notes").fetchall()
    models = json.loads(con.execute("SELECT models FROM col").fetchone()[0])
    con.close()
    return notes, list(models.values())


def _kitab_card(with_sentence: bool = True) -> Card:
    entry = Entry(
        query="كتاب",
        vocalized="كِتَاب",
        bare="كتاب",
        pos="noun",
        definitions=["book"],
        root=("ك", "ت", "ب"),
    )
    sentence = Sentence(id=1, arabic="الكتاب علمي.", english="The book is scientific.") if with_sentence else None
    return Card(entry=entry, sentence=sentence)


def test_to_csv_writes_header_and_rows(tmp_path):
    entry = Entry(
        query="كتاب",
        vocalized="كِتَاب",
        bare="كتاب",
        pos="noun",
        definitions=["book"],
        root=("ك", "ت", "ب"))
    cards = [Card(entry=entry), Card(entry=entry)]

    path = to_csv(cards, tmp_path / "cards.csv")

    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 2
    assert list(rows[0].keys()) == CARD_FIELDS
    assert rows[0]["vocalized"] == "كِتَاب"


def test_to_csv_no_cards(tmp_path):
    path = to_csv([], tmp_path / "empty.csv")

    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    assert reader.fieldnames == CARD_FIELDS
    assert rows == []


def test_to_csv_keeps_arabic_and_empty_values(tmp_path):
    entry = Entry(
        query="كتاب",
        vocalized="كِتَاب",
        bare="كتاب",
        pos="noun",
        definitions=["book"],
        root=("ك", "ت", "ب"),
    )
    sentence = Sentence(id=1, arabic="الكتاب علمي.", english="The book is scientific.")
    cards = [Card(entry=entry, sentence=sentence), Card(entry=entry)]

    path = to_csv(cards, tmp_path / "cards.csv")

    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows[0]["sentence_ar"] == "الكتاب علمي."
    assert rows[0]["root"] == "ك ت ب"
    assert rows[0]["tags"] == "root::ك-ت-ب"
    assert all(rows[1][key] == "" for key in ["sentence_ar", "sentence_en", "sentence_url"])


def test_to_apkg_writes_one_note_per_card(tmp_path):
    path = to_apkg([_kitab_card(), _kitab_card(with_sentence=False)], tmp_path / "deck.apkg")

    notes, _ = _read_apkg(path, tmp_path)
    assert path.exists()
    assert len(notes) == 2
    assert notes[0][2] == notes[1][2]


def test_to_apkg_fields_and_tags(tmp_path):
    path = to_apkg([_kitab_card()], tmp_path / "deck.apkg")

    notes, _ = _read_apkg(path, tmp_path)
    fields = notes[0][0].split("\x1f")
    assert "كِتَاب" in fields
    assert "The book is scientific." in fields
    assert "root::ك-ت-ب" in notes[0][1]


def test_to_apkg_tts_on_and_off(tmp_path):
    with_tts = to_apkg([_kitab_card()], tmp_path / "tts.apkg")
    without_tts = to_apkg([_kitab_card()], tmp_path / "no_tts.apkg", tts=False)

    _, models_on = _read_apkg(with_tts, tmp_path / "on")
    _, models_off = _read_apkg(without_tts, tmp_path / "off")
    assert "{{tts ar_001:vocalized}}" in models_on[0]["tmpls"][0]["qfmt"]
    assert "{{tts" not in models_off[0]["tmpls"][0]["qfmt"]


def test_to_apkg_same_card_same_guid(tmp_path):
    first = to_apkg([_kitab_card()], tmp_path / "a.apkg")
    second = to_apkg([_kitab_card()], tmp_path / "b.apkg")

    notes_a, _ = _read_apkg(first, tmp_path / "a")
    notes_b, _ = _read_apkg(second, tmp_path / "b")
    assert notes_a[0][2] == notes_b[0][2]


def test_to_apkg_escapes_html(tmp_path):
    card = _kitab_card()
    card.entry.definitions = ["a <b> tag"]
    path = to_apkg([card], tmp_path / "deck.apkg")

    notes, _ = _read_apkg(path, tmp_path)
    assert "a &lt;b&gt; tag" in notes[0][0]
