"""Client for Wiktionary (MediaWiki Action API): Arabic dictionary entries.

Fetches a page's wikitext, keeps only its ``==Arabic==`` section, and parses
it into :class:`~jadhr.models.Entry` objects (vocalized form, part of speech,
definitions, root). No API key is needed; Wikimedia asks for a descriptive
User-Agent.
"""

import re

import mwparserfromhell
import pandas as pd
import requests

from jadhr.exceptions import APIError, NoArabicSectionError, RateLimitError, WordNotFoundError
from jadhr.models import Entry
from jadhr.normalize import strip_diacritics

API_URL = "https://en.wiktionary.org/w/api.php"
DEFAULT_USER_AGENT = "jadhr/0.1 (https://github.com/wenyu-kelly-zhou/jadhr)"
POS_HEADINGS = {
    "Noun", "Verb", "Adjective", "Adverb", "Pronoun", "Preposition",
    "Conjunction", "Particle", "Interjection", "Numeral", "Proper noun",
}
HEADING_RE = re.compile(r"^(=+)\s*(.+?)\s*=+\s*$")
AR_PR_RE = re.compile(r"\{\{ar-pr\|([^|}\n]+)")

# ---------------------------------------------------------------------------
# Parsing helpers: pure functions on wikitext, no network
# ---------------------------------------------------------------------------

def _extract_arabic_section(wikitext: str, word: str) -> str:
    """Return the text of the ``==Arabic==`` section of a page.

    Parameters
    ----------
    wikitext : str
        Full wikitext of a Wiktionary page.
    word : str
        The word looked up, used in the error message.

    Returns
    -------
    str
        Everything between ``==Arabic==`` and the next level-2 heading.

    Raises
    ------
    NoArabicSectionError
        If the page has no ``==Arabic==`` section.
    """
    match = re.search(
        r"^==Arabic==\s*$"
        r"(.*?)"
        r"(?=^==[^=]|\Z)",
        wikitext,
        flags=re.MULTILINE | re.DOTALL,
    )

    if match:
        return match.group(1)
    raise NoArabicSectionError(word)


def _parse_root(section: str) -> tuple[str, ...] | None:
    """Find the root letters in an Arabic section.

    Parameters
    ----------
    section : str
        Text of the ``==Arabic==`` section.

    Returns
    -------
    tuple of str or None
        Root letters from ``{{ar-rootbox|...}}``, e.g. ``("ك", "ت", "ب")``,
        or ``None`` if the section has no root.
    """
    code = mwparserfromhell.parse(section)
    templates = code.filter_templates()
    for template in templates:
        if template.name.matches("ar-rootbox"):
            if template.has(1):
                root_str = str(template.get(1).value).strip()
                return tuple(root_str.split())
    return None


def _parse_entries(section: str, query: str) -> list[Entry]:
    """Split an Arabic section into one Entry per etymology and part of speech.

    Parameters
    ----------
    section : str
        Text of the ``==Arabic==`` section.
    query : str
        The word as the user typed it, stored in each Entry.

    Returns
    -------
    list of Entry
        One Entry for each part-of-speech heading (Noun, Verb, ...).
    """
    root = _parse_root(section)
    entries: list[dict] = []
    vocalized: str | None = None
    current: dict | None = None

    for line in section.splitlines():
        heading = HEADING_RE.match(line)
        if heading:
            title = heading.group(2)
            if current is not None:
                entries.append(current)
                current = None
            if title.startswith("Etymology"):
                vocalized = None
            elif title in POS_HEADINGS:
                current = {"pos": title.lower(), "vocalized": vocalized, "definitions": []}
            continue

        pr = AR_PR_RE.match(line)
        if pr:
            vocalized = pr.group(1).strip()
            continue

        if current is not None and line.startswith("# "):
            text = mwparserfromhell.parse(line[2:]).strip_code().strip()
            if text:
                current["definitions"].append(text)

    if current is not None:
        entries.append(current)

    return [
        Entry(
            query=query,
            vocalized=c["vocalized"],
            bare=strip_diacritics(c["vocalized"]),
            pos=c["pos"],
            definitions=c["definitions"],
            root=root,
        )
        for c in entries
        if c["vocalized"]
    ]


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class WiktionaryClient:
    """Look up Arabic words on English Wiktionary.

    Parameters
    ----------
    user_agent : str, optional
        User-Agent header sent with every request. Wikimedia asks for one
        that identifies the tool and a way to contact its author.
    timeout : float, optional
        Seconds to wait for a response before giving up.
    session : requests.Session or None, optional
        Session used for all requests. A new one is created if ``None``.

    Examples
    --------
    >>> client = WiktionaryClient()
    >>> entries = client.lookup("كتاب")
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

    def _make_request(self, params: dict[str, str]) -> dict:
        """Send a GET request to the MediaWiki API and return the JSON body.

        Parameters
        ----------
        params : dict
            Query parameters, e.g. ``action``, ``page``, ``prop``.

        Returns
        -------
        dict
            The decoded JSON response.

        Raises
        ------
        RateLimitError
            If the API answers with HTTP 429.
        APIError
            If the request times out, the network is unreachable, the API
            answers with another HTTP error, or the response is not valid JSON.
        """
        full_params = {**params, "format": "json", "formatversion": "2"}
        try:
            response = self.session.get(API_URL, params=full_params, timeout=self.timeout)
        except requests.exceptions.Timeout as e:
            raise APIError("Wiktionary", f"request timed out after {self.timeout} seconds") from e
        except requests.exceptions.ConnectionError as e:
            raise APIError("Wiktionary", "could not connect; check your network") from e
        except requests.exceptions.RequestException as e:
            raise APIError("Wiktionary", "request failed") from e

        if response.status_code == 429:
            raise RateLimitError("Wiktionary", "too many requests; wait and try again", status_code=429)
        try:
            response.raise_for_status()
        except requests.exceptions.HTTPError as e:
            raise APIError(
                "Wiktionary",
                f"server returned HTTP {response.status_code}",
                status_code=response.status_code,
            ) from e

        try:
            return response.json()
        except ValueError as e:
            raise APIError("Wiktionary", "response is not valid JSON") from e

    def get_wikitext(self, word: str) -> str:
        """Fetch the wikitext of the Wiktionary page for ``word``.

        Diacritics are removed first, because page titles are unvocalized.

        Parameters
        ----------
        word : str
            Arabic word, with or without diacritics.

        Returns
        -------
        str
            The page's full wikitext.

        Raises
        ------
        WordNotFoundError
            If Wiktionary has no page with that title.
        RateLimitError, APIError
            If the request fails.
        """
        response = self._make_request({
            "action": "parse",
            "page": strip_diacritics(word),
            "prop": "wikitext",
            })
        if "error" in response:
            if response["error"].get("code") == "missingtitle":
                raise WordNotFoundError(word)
            raise APIError("Wiktionary", f"API returned error: {response['error'].get('info')}")
        return response["parse"]["wikitext"]

    def lookup(self, word: str, pos: str | None = None) -> list[Entry]:
        """Look up an Arabic word and return its entries.

        Parameters
        ----------
        word : str
            Arabic word, with or without diacritics.
        pos : str or None, optional
            Keep only entries with this part of speech, e.g. ``"noun"``.

        Returns
        -------
        list of Entry
            One Entry per etymology and part of speech.

        Raises
        ------
        WordNotFoundError
            If Wiktionary has no page for the word.
        NoArabicSectionError
            If the page has no Arabic section.
        RateLimitError, APIError
            If the request fails.
        """
        wikitext = self.get_wikitext(word)
        section = _extract_arabic_section(wikitext, word)
        raw_entries = _parse_entries(section, word)
        if pos is None:
            return raw_entries
        entries = [e for e in raw_entries if e.pos == pos.lower()]
        return entries


    def lookup_df(self, word: str, pos: str | None = None) -> pd.DataFrame:
        """Like :meth:`lookup`, but return a DataFrame.

        Parameters
        ----------
        word : str
            Arabic word, with or without diacritics.
        pos : str or None, optional
            Keep only entries with this part of speech.

        Returns
        -------
        pandas.DataFrame
            One row per entry, with columns ``query``, ``vocalized``, ``bare``,
            ``pos``, ``definitions`` and ``root``.
        """
        entries = self.lookup(word, pos=pos)
        data = [
            (
                e.query,
                e.vocalized,
                e.bare,
                e.pos,
                "; ".join(e.definitions),
                " ".join(e.root) if e.root else None
            )
            for e in entries
        ]
        return pd.DataFrame(data, columns=["query", "vocalized", "bare",
                                           "pos", "definitions", "root"])

    def words_from_root(self, root: tuple[str, ...], limit: int = 50) -> list[str]:
        """List Arabic words built on the same root.

        Reads the Wiktionary category for the root and follows
        ``cmcontinue`` to page through all members.

        Parameters
        ----------
        root : tuple of str
            Root letters, e.g. ``("ك", "ت", "ب")``.
        limit : int, optional
            Stop after this many words.

        Returns
        -------
        list of str
            Page titles in the root's category.

        Raises
        ------
        RateLimitError, APIError
            If a request fails.
        """
        raise NotImplementedError