import responses

from jadhr import CardBuilder
from jadhr.models import CARD_FIELDS
from jadhr.tatoeba import BASE_URL
from jadhr.wiktionary import API_URL


@responses.activate
def test_build_makes_one_card_per_entry(wiktionary_kitab, tatoeba_kitab, tatoeba_empty):
    responses.add(responses.GET, API_URL, json=wiktionary_kitab)
    responses.add(responses.GET, BASE_URL, json=tatoeba_kitab)
    responses.add(responses.GET, BASE_URL, json=tatoeba_empty)
    cards = CardBuilder().build(["كتاب"])

    assert [c.entry.vocalized for c in cards] == ["كِتَاب", "كُتَّاب", "كُتَّاب"]
    assert [c.sentence is None for c in cards] == [False, False, True]


@responses.activate
def test_build_distribute_different_cards_with_different_sentences(wiktionary_kitab, tatoeba_kitab, tatoeba_empty):
    responses.add(responses.GET, API_URL, json=wiktionary_kitab)
    responses.add(responses.GET, BASE_URL, json=tatoeba_kitab)
    responses.add(responses.GET, BASE_URL, json=tatoeba_empty)

    cards = CardBuilder().build(["كتاب"])
    ids = [c.sentence.id for c in cards if c.sentence is not None]

    assert len(set(ids)) == len(ids)


@responses.activate
def test_build_skips_missing_word(wiktionary_missing):
    responses.add(responses.GET, API_URL, json=wiktionary_missing)
    builder = CardBuilder()
    cards = builder.build(["كككككك"])

    assert cards == []
    assert "كككككك" in builder.skipped


@responses.activate
def test_build_omit_blank():
    builder = CardBuilder()
    cards = builder.build(["  ", ""])

    assert cards == []
    assert builder.skipped == {}
    assert len(responses.calls) == 0


@responses.activate
def test_build_nothing_after_filter_pos(wiktionary_kitab):
    responses.add(responses.GET, API_URL, json=wiktionary_kitab)
    builder = CardBuilder()
    cards = builder.build(["كتاب"], pos="verb")

    assert cards == []
    assert "كتاب" in builder.skipped


@responses.activate
def test_build_sentences_not_enough(wiktionary_ktb):
    two_sentences = {
        "data": [
            {"id": 1, "text": "كتب الولد.", "translations": [{"lang": "eng", "text": "The boy wrote."}]},
            {"id": 2, "text": "هذه كتب.", "translations": [{"lang": "eng", "text": "These are books."}]},
        ],
        "paging": {"total": 2, "has_next": False},
    }
    responses.add(responses.GET, API_URL, json=wiktionary_ktb)
    responses.add(responses.GET, BASE_URL, json=two_sentences)
    cards = CardBuilder().build(["كتب"])

    assert cards[0].sentence is not None
    assert cards[1].sentence is not None
    assert all(c.sentence is None for c in cards[2:])


@responses.activate
def test_build_df(wiktionary_kitab, tatoeba_kitab):
    responses.add(responses.GET, API_URL, json=wiktionary_kitab)
    responses.add(responses.GET, BASE_URL, json=tatoeba_kitab)
    df = CardBuilder().build_df(["كتاب"])

    assert len(df) == 3
    assert list(df.columns) == CARD_FIELDS
