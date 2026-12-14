"""Client for the Tatoeba API v1: Arabic example sentences with translations.

The API is public and read-only, so no API key is needed.
See https://api.tatoeba.org/ for the documentation.
"""

import re

import pandas as pd
import requests

from jadhr.exceptions import APIError, RateLimitError
from jadhr.models import Sentence
from jadhr.normalize import strip_diacritics


BASE_URL = "https://api.tatoeba.org/v1/sentences"
DEFAULT_USER_AGENT = "jadhr/0.1 (https://github.com/wenyu-kelly-zhou/jadhr)"
SOURCE_LANG = "ara"
PAGE_SIZE = 50


def _contains_word(text: str, word: str) -> bool:
    """Check whether ``word`` appears in ``text`` as a whole word.

    - Ignore diacritics
    - Allow prefixes: و/ف, then ب/ك/ل, then ال
    - Allow tanwin and alif at the end
    - Do not allow attached pronouns (suffixes)

    Parameters
    ----------
    text : str
        Arabic sentence to search.
    word : str
        Arabic word to look for.

    Returns
    -------
    bool
        ``True`` if at least one token in ``text`` matches ``word``.
    """
    clean_text = strip_diacritics(text)
    clean_word = strip_diacritics(word)
    tokens = re.findall(r"[\u0621-\u064A]+", clean_text)
    pattern = re.compile(rf"[وف]?[بكل]?(?:ال|ل)?{re.escape(clean_word)}ا?")

    for token in tokens:
        if pattern.fullmatch(token):
            return True

    return False


class TatoebaClient:
    """Search Tatoeba for Arabic example sentences.

    Parameters
    ----------
    user_agent : str, optional
        User-Agent header sent with every request.
    timeout : float, optional
        Seconds to wait for a response before giving up.
    session : requests.Session or None, optional
        Session used for all requests. A new one is created if ``None``.

    Examples
    --------
    >>> client = TatoebaClient()
    >>> sentences = client.search_sentences("كتاب", max_results=3)
    """
    def __init__(
        self,
        user_agent: str = DEFAULT_USER_AGENT,
        timeout: float = 10,
        session: requests.Session | None = None,
    ) -> None:
        self.timeout = timeout
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": user_agent})

    def _make_request(self, url: str, params: dict[str, str | int] | None = None) -> dict:
        """Send a GET request to the Tatoeba API and return the JSON response.

        Parameters
        ----------
        url : str
            The URL to send the request.
        params : dict or None, optional
            Query parameters to include in the request.

        Returns
        -------
        dict
            The JSON response from the API.

        Raises
        ------
        APIError
            If the request times out, the network is unreachable, the API
            answers with another HTTP error, or the response is not valid JSON.
        RateLimitError
            If the API returns a 429 status code (rate limit exceeded).
        """
        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
        except requests.exceptions.Timeout as e:
            raise APIError("Tatoeba", f"request timed out after {self.timeout} seconds") from e
        except requests.exceptions.ConnectionError as e:
            raise APIError("Tatoeba", "could not connect; check your network") from e
        except requests.exceptions.RequestException as e:
            raise APIError("Tatoeba", "request failed") from e

        if response.status_code == 429:
            raise RateLimitError("Tatoeba", "too many requests; wait and try again", status_code=429)
        try:
            response.raise_for_status()
        except requests.exceptions.HTTPError as e:
            raise APIError(
                "Tatoeba",
                f"server returned HTTP {response.status_code}",
                status_code=response.status_code,
            ) from e

        try:
            return response.json()
        except ValueError as e:
            raise APIError("Tatoeba", "response is not valid JSON") from e

    def _parse_sentence(self, raw: dict, translation_lang: str = "eng") -> Sentence | None:
        """Parse a raw sentence from the Tatoeba API into a Sentence object.

        Parameters
        ----------
        raw : dict
            The raw sentence data from the API.
        translation_lang : str, optional
            The language code of the translation to extract. Default is "eng" (English).

        Returns
        -------
        Sentence or None
            The sentence with its first translation in ``translation_lang``, or ``None`` if it has no such translation.
        """
        translations = raw.get("translations", [])
        for translation in translations:
            if translation.get("lang") == translation_lang:
                return Sentence(
                    id=raw["id"],
                    arabic=raw["text"],
                    english=translation["text"],
                )
        return None

    def search_sentences(
            self,
            word: str,
            max_results: int = 5,
            max_pages: int = 3,
            translation_lang: str = "eng",
        ) -> list[Sentence]:
        """Find Arabic sentences that contain ``word`` and have a translation.

        Parameters
        ----------
        word : str
            Arabic word to search for.
        max_results : int, optional
            Stop once this many sentences are found.
        max_pages : int, optional
            Safety limit on the number of pages requested.
        translation_lang : str, optional
            Language code of the translation, e.g. ``"eng"``.

        Returns
        -------
        list of Sentence
            Up to ``max_results`` sentences; empty if none were found.

        Raises
        ------
        RateLimitError, APIError
            If a request fails.
        """
        sentences: list[Sentence] = []
        url = BASE_URL
        params: dict[str, str | int] | None = {
            "lang": SOURCE_LANG,
            "q": word,
            "sort": "relevance",
            "showtrans:lang": translation_lang,
            "limit": PAGE_SIZE,
        }

        for _ in range(max_pages):
            data = self._make_request(url, params)

            for raw in data.get("data", []):
                sentence = self._parse_sentence(raw, translation_lang)
                if sentence is not None and _contains_word(sentence.arabic, word):
                    sentences.append(sentence)
                    if len(sentences) >= max_results:
                        return sentences

            paging = data.get("paging", {})
            if not paging.get("has_next") or not paging.get("next"):
                break
            url = paging.get("next")
            params = None

        return sentences

    def search_sentences_df(self, word: str, **kwargs) -> pd.DataFrame:
        """Like :meth:`search_sentences`, but return a DataFrame.

        Parameters
        ----------
        word : str
            Arabic word to search for.
        **kwargs
            Passed on to :meth:`search_sentences`.

        Returns
        -------
        pandas.DataFrame
            One row per sentence, with columns ``id``, ``arabic``, ``english`` and ``url``.
        """
        sentences = self.search_sentences(word, **kwargs)
        data = [(s.id, s.arabic, s.english, s.url) for s in sentences]
        return pd.DataFrame(data, columns=["id", "arabic", "english", "url"])
