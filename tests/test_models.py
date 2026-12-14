import pytest

from jadhr import Entry, Sentence, Card


def _entry(root: tuple[str, ...] | None = ("ك", "ت", "ب")) -> Entry:
    return Entry(
        query="كتاب",
        vocalized="كِتَاب",
        bare="كتاب",
        pos="noun",
        definitions=["book", "letter"],
        root=root,
    )


def test_sentence_url():
    sentence = Sentence(id=13146403, arabic="مرحبا", english="Hello")
    assert sentence.url == "https://tatoeba.org/en/sentences/show/13146403"


def test_card_to_dict_with_sentence():
    sentence = Sentence(id=1, arabic="الكتاب علمي.", english="The book is scientific.")
    card = Card(entry=_entry(), sentence=sentence)
    d = card.to_dict()

    assert d["vocalized"] == "كِتَاب"
    assert d["definitions"] == "book; letter"
    assert d["root"] == "ك ت ب"
    assert d["tags"] == "root::ك-ت-ب"
    assert d["sentence_ar"] == "الكتاب علمي."
    assert d["sentence_url"] == sentence.url


def test_card_to_dict_without_sentence():
    card = Card(entry=_entry())
    d = card.to_dict()

    assert d["sentence_ar"] == ""
    assert d["sentence_en"] == ""
    assert d["sentence_url"] == ""
    assert all(isinstance(v, str) for v in d.values())


def test_card_to_dict_without_root():
    card = Card(entry=_entry(root=None))
    d = card.to_dict()

    assert d["root"] == ""
    assert d["tags"] == ""
    assert all(isinstance(v, str) for v in d.values())
