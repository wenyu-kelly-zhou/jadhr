import pytest

from jadhr import Entry, Sentence, Card


def test_sentence_url():
    sentence = Sentence(id=13146403, arabic="مرحبا", english="Hello")
    assert sentence.url == "https://tatoeba.org/en/sentences/show/13146403"
