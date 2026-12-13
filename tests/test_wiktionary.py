import pytest
import requests
import responses

from jadhr import APIError, RateLimitError, WiktionaryClient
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
