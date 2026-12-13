"""Client for the Tatoeba API v1: Arabic example sentences with translations.

The API is public and read-only, so no API key is needed.
See https://api.tatoeba.org/ for the documentation.
"""

import pandas as pd
import requests

from jadhr.exceptions import APIError, RateLimitError
from jadhr.models import Sentence

BASE_URL = "https://api.tatoeba.org/v1/sentences"
DEFAULT_USER_AGENT = "jadhr/0.1 (https://github.com/wenyu-kelly-zhou/jadhr)"
SOURCE_LANG = "ara"


class TatoebaClient():
    """Search Tatoeba for Arabic example sentences.

    Parameters
    ----------
    user_agent : str, optional
        User-Agent header sent with every request.
    timeout : float, optional
        Seconds to wait for a response before giving up.
    session : requests.Session or None, optional
        Session used for all requests. A new one is created if ``None``.
        Pass your own session to reuse connections or to mock requests in tests.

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
            If the API returns a non-200 status code.
        RateLimitError
            If the API returns a 429 status code (rate limit exceeded).
        """
        raise NotImplementedError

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
                    english=translation["text"]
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
            raise NotImplementedError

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
        raise NotImplementedError