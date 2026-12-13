import pytest

from jadhr import JadhrError, WordNotFoundError, NoArabicSectionError, APIError, RateLimitError


def test_word_not_found_error_stores_word_and_message():
    with pytest.raises(WordNotFoundError) as exc_info:
        raise WordNotFoundError("كتاب")

    err = exc_info.value
    assert err.word == "كتاب"
    assert "كتاب" in str(err)
    assert isinstance(err, JadhrError)


def test_no_arabic_section_error_stores_word_and_message():
    with pytest.raises(NoArabicSectionError) as exc_info:
        raise NoArabicSectionError("كتاب")

    err = exc_info.value
    assert err.word == "كتاب"
    assert "كتاب" in str(err)
    assert isinstance(err, JadhrError)


def test_api_error_stores_service_message_and_status_code():
    with pytest.raises(APIError) as exc_info:
        raise APIError("Tatoeba", "Service unavailable", status_code=503)

    err = exc_info.value
    assert err.service == "Tatoeba"
    assert err.message in str(err)
    assert err.status_code == 503
    assert isinstance(err, JadhrError)


def test_api_error_with_status_code_as_none():
    with pytest.raises(APIError) as exc_info:
        raise APIError("Wiktionary", "Service unavailable")

    err = exc_info.value
    assert err.service == "Wiktionary"
    assert err.message in str(err)
    assert err.status_code is None
    assert isinstance(err, JadhrError)
    

def test_rate_limit_error_is_subclass_of_api_error():
    with pytest.raises(APIError) as exc_info:
        raise RateLimitError("Tatoeba", "Rate limit exceeded", status_code=429)

    err = exc_info.value
    assert err.status_code == 429
