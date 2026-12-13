import pytest
import requests
import responses

from jadhr import APIError, RateLimitError, Sentence, TatoebaClient
from jadhr.tatoeba import BASE_URL, DEFAULT_USER_AGENT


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
