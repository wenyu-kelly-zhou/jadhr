import pytest
import requests
import responses

from jadhr import APIError, WordNotFoundError, RateLimitError, WiktionaryClient
from jadhr.wiktionary import API_URL, DEFAULT_USER_AGENT


@responses.activate
def test_make_request_success(wiktionary_kitab):
    responses.add(responses.GET, API_URL, json=wiktionary_kitab, status=200)
    result = WiktionaryClient()._make_request({"action": "parse", "page": "كتاب"})
    assert result == wiktionary_kitab


@responses.activate
def test_make_request_raises_rate_limit_error_on_429():
    responses.add(responses.GET, API_URL, status=429)
    with pytest.raises(RateLimitError) as exc_info:
        WiktionaryClient()._make_request({"action": "parse", "page": "كتاب"})
    assert exc_info.value.status_code == 429
    assert exc_info.value.service == "Wiktionary"


@responses.activate
def test_make_request_raises_api_error_on_500():
    responses.add(responses.GET, API_URL, status=500)
    with pytest.raises(APIError) as exc_info:
        WiktionaryClient()._make_request({"action": "parse", "page": "كتاب"})
    assert exc_info.value.status_code == 500
    assert not isinstance(exc_info.value, RateLimitError)
    assert exc_info.value.service == "Wiktionary"


@responses.activate
def test_make_request_raises_timeout_error():
    responses.add(responses.GET, API_URL, body=requests.exceptions.Timeout())
    with pytest.raises(APIError) as exc_info:
        WiktionaryClient()._make_request({"action": "parse", "page": "كتاب"})
    assert exc_info.value.status_code is None
    assert exc_info.value.service == "Wiktionary"


@responses.activate
def test_make_request_raises_connection_error():
    responses.add(responses.GET, API_URL, body=requests.exceptions.ConnectionError())
    with pytest.raises(APIError) as exc_info:
        WiktionaryClient()._make_request({"action": "parse", "page": "كتاب"})
    assert exc_info.value.status_code is None
    assert exc_info.value.service == "Wiktionary"


@responses.activate
def test_make_request_raises_not_json():
    responses.add(responses.GET, API_URL, body="<html>", status=200)
    with pytest.raises(APIError) as exc_info:
        WiktionaryClient()._make_request({"action": "parse", "page": "كتاب"})
    assert "JSON" in str(exc_info.value)


@responses.activate
def test_make_request_sends_user_agent_and_format_params(wiktionary_missing):
    responses.add(responses.GET, API_URL, json=wiktionary_missing, status=200)
    WiktionaryClient()._make_request({"action": "parse", "page": "كتاب"})
    params = responses.calls[0].request.params
    assert responses.calls[0].request.headers["User-Agent"] == DEFAULT_USER_AGENT
    assert params["format"] == "json"
    assert params["formatversion"] == "2"
    assert params["action"] == "parse"


@responses.activate
def test_get_wikitext_success(wiktionary_kitab):
    responses.add(responses.GET, API_URL, json=wiktionary_kitab, status=200)
    result = WiktionaryClient().get_wikitext("كتاب")
    assert result == wiktionary_kitab["parse"]["wikitext"]
    assert "==Arabic==" in result


@responses.activate
def test_get_wikitext_raises_word_not_found_error(wiktionary_missing):
    responses.add(responses.GET, API_URL, json=wiktionary_missing, status=200)
    with pytest.raises(WordNotFoundError) as exc_info:
        WiktionaryClient().get_wikitext("كتاب")
    assert exc_info.value.word == "كتاب"


@responses.activate
def test_get_wikitext_raises_other_error():
    responses.add(responses.GET,
                  API_URL,
                  json={"error": {"code": "invalidtitle", "info": "Bad title"}},
                  status=200)
    with pytest.raises(APIError) as exc_info:
        WiktionaryClient().get_wikitext("كتاب")
    assert exc_info.value.service == "Wiktionary"
    assert "Bad title" in str(exc_info.value.message)
    assert not isinstance(exc_info.value, WordNotFoundError)


@responses.activate
def test_get_wikitext_strip_diacritics_before_search(wiktionary_kitab):
    responses.add(responses.GET, API_URL, json=wiktionary_kitab, status=200)
    WiktionaryClient().get_wikitext("كِتَاب")
    assert responses.calls[0].request.params["page"] == "كتاب"


@responses.activate
def test_get_wikitext_param_correct(wiktionary_kitab):
    responses.add(responses.GET, API_URL, json=wiktionary_kitab, status=200)
    WiktionaryClient().get_wikitext("كتاب")
    assert responses.calls[0].request.params["action"] == "parse"
    assert responses.calls[0].request.params["prop"] == "wikitext"
