import pytest
import requests
import responses

from jadhr import APIError, RateLimitError, Sentence, TatoebaClient
from jadhr.tatoeba import BASE_URL, DEFAULT_USER_AGENT, PAGE_SIZE, _contains_word


def _sentence(id: int, english: bool = True) -> dict:
    """One fake sentence, with or without an English translation."""
    translations = [{"lang": "eng", "text": f"Sentence {id}"}] if english else []
    return {"id": id, "text": "هذا كتاب.", "translations": translations}


def _page(sentences: list[dict], next_url: str | None = None) -> dict:
    """One fake page of API results; a next_url means there is another page."""
    if next_url is None:
        paging = {"total": len(sentences), "has_next": False}
    else:
        paging = {"total": 100, "has_next": True, "next": next_url}
    return {"data": sentences, "paging": paging}


def test_contains_word():
    assert _contains_word("الكتاب علمي.", "كتاب") == True
    assert _contains_word("كتبوا كتابا.", "كتاب") == True
    assert _contains_word("وبالكتاب", "كتاب") == True
    assert _contains_word("للكتاب", "كتاب") == True
    assert _contains_word("الكِتَابُ", "كتاب") == True
    assert _contains_word("أعادوا كتابته.", "كتاب") == False
    assert _contains_word("بيتي", "بيت") == False


@responses.activate
def test_search_sentences_keeps_whole_words_only(tatoeba_kitab):
    responses.add(responses.GET, BASE_URL, json=tatoeba_kitab, status=200)
    result = TatoebaClient().search_sentences("كتاب", max_results=5, max_pages=1)

    assert len(result) == 2
    assert result[0].arabic == "الكتاب علمي."
    assert result[1].arabic == "كتبوا كتابا."


@responses.activate
def test_make_request_success(tatoeba_empty):
    responses.add(responses.GET, BASE_URL, json=tatoeba_empty, status=200)
    result = TatoebaClient()._make_request(BASE_URL)
    assert result == tatoeba_empty


@responses.activate
def test_make_request_raises_rate_limit_error_on_429():
    responses.add(responses.GET, BASE_URL, status=429)
    with pytest.raises(RateLimitError) as exc_info:
        TatoebaClient()._make_request(BASE_URL)
    assert exc_info.value.status_code == 429
    assert exc_info.value.service == "Tatoeba"


@responses.activate
def test_make_request_raises_api_error_on_500():
    responses.add(responses.GET, BASE_URL, status=500)
    with pytest.raises(APIError) as exc_info:
        TatoebaClient()._make_request(BASE_URL)
    assert exc_info.value.status_code == 500
    assert not isinstance(exc_info.value, RateLimitError)
    assert exc_info.value.service == "Tatoeba"


@responses.activate
def test_make_request_raises_timeout_error():
    responses.add(responses.GET, BASE_URL, body=requests.exceptions.Timeout())
    with pytest.raises(APIError) as exc_info:
        TatoebaClient()._make_request(BASE_URL)
    assert exc_info.value.status_code is None
    assert exc_info.value.service == "Tatoeba"


@responses.activate
def test_make_request_raises_connection_error():
    responses.add(responses.GET, BASE_URL, body=requests.exceptions.ConnectionError())
    with pytest.raises(APIError) as exc_info:
        TatoebaClient()._make_request(BASE_URL)
    assert exc_info.value.status_code is None
    assert exc_info.value.service == "Tatoeba"


@responses.activate
def test_make_request_raises_not_json():
    responses.add(responses.GET, BASE_URL, body="<html>", status=200)
    with pytest.raises(APIError) as exc_info:
        TatoebaClient()._make_request(BASE_URL)
    assert "JSON" in str(exc_info.value)


@responses.activate
def test_make_request_sends_user_agent(tatoeba_empty):
    responses.add(responses.GET, BASE_URL, json=tatoeba_empty, status=200)
    TatoebaClient()._make_request(BASE_URL)
    assert responses.calls[0].request.headers["User-Agent"] == DEFAULT_USER_AGENT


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
        "translations": [
            {"lang": "fra", "text": "Le livre est agréable."},
        ],
    }
    result = TatoebaClient()._parse_sentence(raw)
    assert result is None


def test_parse_sentence_with_multiple_english_translations():
    raw = {
        "id": 1,
        "text": "الكتاب ممتع.",
        "translations": [
            {"lang": "eng", "text": "The book is enjoyable."},
            {"lang": "eng", "text": "The book is enjoyable!"},
        ],
    }
    result = TatoebaClient()._parse_sentence(raw)
    assert result == Sentence(id=1, arabic="الكتاب ممتع.", english="The book is enjoyable.")


def test_parse_sentence_with_different_translation_language():
    raw = {
        "id": 1,
        "text": "الكتاب ممتع.",
        "translations": [
            {"lang": "fra", "text": "Le livre est agréable."},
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


@responses.activate
def test_search_sentences_stops_at_max_results(tatoeba_kitab):
    responses.add(responses.GET, BASE_URL, json=tatoeba_kitab)
    result = TatoebaClient().search_sentences("كتاب", max_results=2)

    assert len(result) == 2
    assert len(responses.calls) == 1


@responses.activate
def test_search_sentences_stops_when_no_next_page():
    responses.add(responses.GET, BASE_URL, json=_page([_sentence(1)]))
    result = TatoebaClient().search_sentences("كتاب")

    assert len(result) == 1
    assert len(responses.calls) == 1

@responses.activate
def test_search_sentences_stops_at_max_pages():
    next_url = BASE_URL + "?after=book"
    responses.add(responses.GET, BASE_URL, json=_page([_sentence(1001)], next_url=next_url))
    TatoebaClient().search_sentences("كتاب", max_results=100, max_pages=3)

    assert len(responses.calls) == 3


@responses.activate
def test_search_sentences_follows_next_url():
    next_url = BASE_URL + "?after=book"
    responses.add(responses.GET, BASE_URL, json=_page([_sentence(1001)], next_url=next_url))
    responses.add(responses.GET, BASE_URL, json=_page([_sentence(1002), _sentence(1003)]))

    result = TatoebaClient().search_sentences("كتاب", max_results=5)

    assert [s.id for s in result] == [1001, 1002, 1003]
    assert len(responses.calls) == 2
    assert responses.calls[1].request.url == next_url


@responses.activate
def test_search_sentences_skips_sentences_without_translation():
    responses.add(responses.GET, BASE_URL, json=_page([_sentence(1, english=False), _sentence(2)]))

    result = TatoebaClient().search_sentences("كتاب", max_results=5)

    assert [s.id for s in result] == [2]


@responses.activate
def test_search_sentences_returns_empty_list(tatoeba_empty):
    responses.add(responses.GET, BASE_URL, json=tatoeba_empty, status=200)
    result = TatoebaClient().search_sentences("كككككك")
    assert result == []
    assert len(responses.calls) == 1


@responses.activate
def test_search_sentences_param_correct(tatoeba_kitab):
    responses.add(responses.GET, BASE_URL, json=tatoeba_kitab, status=200)
    TatoebaClient().search_sentences("كتاب")

    assert responses.calls[0].request.params["lang"] == "ara"
    assert responses.calls[0].request.params["q"] == "كتاب"
    assert responses.calls[0].request.params["sort"] == "relevance"
    assert responses.calls[0].request.params["showtrans:lang"] == "eng"
    assert responses.calls[0].request.params["limit"] == str(PAGE_SIZE)


@responses.activate
def test_search_sentences_df_with_results(tatoeba_kitab):
    responses.add(responses.GET, BASE_URL, json=tatoeba_kitab, status=200)
    df = TatoebaClient().search_sentences_df("كتاب", max_pages=1)

    assert len(df) == 2
    assert list(df.columns) == ["id", "arabic", "english", "url"]
    assert df.iloc[0]["id"] == 13462733
    assert df.iloc[0]["arabic"] == "الكتاب علمي."
    assert df.iloc[0]["english"] == "The book is scientific."
    assert df.iloc[0]["url"].endswith("13462733")


@responses.activate
def test_search_sentences_df_without_results(tatoeba_empty):
    responses.add(responses.GET, BASE_URL, json=tatoeba_empty)
    df = TatoebaClient().search_sentences_df("كككككك")

    assert len(df) == 0
    assert list(df.columns) == ["id", "arabic", "english", "url"]
