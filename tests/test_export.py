import csv

from jadhr import Card, Entry, Sentence, to_csv
from jadhr.models import CARD_FIELDS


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
