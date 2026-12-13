from jadhr import TatoebaClient, Sentence


def test_parse_sentence_with_english_translation(tatoeba_kitab):
    raw = tatoeba_kitab["data"][0]
    result = TatoebaClient()._parse_sentence(raw)
    assert result == Sentence(id=13462733, arabic="الكتاب علمي.", english="The book is scientific.")


def test_parse_sentence_without_translation(tatoeba_kitab):
    raw = tatoeba_kitab["data"][1]
    result = TatoebaClient()._parse_sentence(raw)
    assert result is None


def test_parse_sentence_without_english_translation():
    raw = {
        "id": 1,
        "text": "الكتاب ممتع.",
        "translations": [{"lang": "fra", "text": "Le livre est agréable."},
        ],
    }
    result = TatoebaClient()._parse_sentence(raw)
    assert result is None


def test_parse_sentence_with_multiple_english_translations():
    raw = {
        "id": 1,
        "text": "الكتاب ممتع.",
        "translations": [{"lang": "eng", "text": "The book is enjoyable."},
                         {"lang": "eng", "text": "The book is enjoyable!"},
        ],
    }
    result = TatoebaClient()._parse_sentence(raw)
    assert result == Sentence(id=1, arabic="الكتاب ممتع.", english="The book is enjoyable.")


def test_parse_sentence_with_different_translation_language():
    raw = {
        "id": 1,
        "text": "الكتاب ممتع.",
        "translations": [{"lang": "fra", "text": "Le livre est agréable."},
        ],
    }
    result = TatoebaClient()._parse_sentence(raw, translation_lang="fra")
    assert result == Sentence(id=1, arabic="الكتاب ممتع.", english="Le livre est agréable.")


def test_parse_sentence_full_page(tatoeba_kitab):
    count = 0
    client = TatoebaClient()
    for raw in tatoeba_kitab["data"]:
        result = client._parse_sentence(raw)
        if result is not None:
            count += 1
    assert count == 4
