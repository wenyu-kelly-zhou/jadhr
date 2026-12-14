"""Client for Wiktionary (MediaWiki Action API): Arabic dictionary entries.

1. fetches a page's wikitext
2. keeps only its ``==Arabic==`` section
3. parses it into :class:`~jadhr.models.Entry` objects (vocalized form, part of speech, definitions, root)
4. Wikimedia only asks for a descriptive User-Agent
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
AR_PR_RE = re.compile(r"^\*?\s*\{\{ar-pr\|([^|}\n]+)")
MODIFIER_RE = re.compile(r"<[^>]*>")
ARABIC_FORM_RE = re.compile(r"[\u0600-\u06FF]+(?: [\u0600-\u06FF]+)*")
EMPTY_PARENS_RE = re.compile(r"\(\s*\+?\s*\)")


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


def _template_definition(line: str) -> str | None:
    """Build a definition from a template-only line

    Parameters
    ----------
    line : str
        A line of wikitext with definition

    Returns
    -------
    str or None
        ``None`` if there is no template with Arabic parameter
    """
    templates = mwparserfromhell.parse(line).filter_templates()
    for template in templates:
        name = str(template.name).strip().removeprefix("ar-")

        for param in template.params:
            if param.showkey:
                continue

            value = str(param.value).strip()
            if re.search(r"[\u0600-\u06FF]", value):
                return f"{name} {value}"

    return None


def _clean_form(value: str) -> str:
    """Keep the first spelling of a template value and drop its modifiers.

    Parameters
    ----------
    value : str
        A value from ``{{ar-pr}}`` or a headword template, e.g.
        ``"جَمِيل,gamīl<a:Egypt>"``.

    Returns
    -------
    str
        The first comma-separated spelling without ``<...>`` modifiers,
        e.g. ``"جَمِيل"``.
    """
    first = value.split(",")[0]
    return MODIFIER_RE.sub("", first).strip()


def _parse_headword(line: str) -> str | None:
    """Read the vocalized form from a headword template.

    Parameters
    ----------
    line : str
        The line under a part-of-speech heading, e.g. ``{{ar-noun|كَتْب|m}}``.

    Returns
    -------
    str or None
        The first positional argument that is written only in Arabic
        letters, or ``None`` if there is none (``{{ar-verb}}`` gives
        conjugation codes, not a spelling).
    """
    if not line.startswith("{{ar-"):
        return None
    templates = mwparserfromhell.parse(line).filter_templates()
    if not templates:
        return None
    for param in templates[0].params:
        if param.showkey:
            continue
        form = _clean_form(str(param.value))
        if ARABIC_FORM_RE.fullmatch(form):
            return form
    return None


def _clean_definition(text: str) -> str:
    """Remove punctuation left behind after templates are stripped.

    Parameters
    ----------
    text : str
        A definition after ``strip_code()``, e.g. ``"some (+)"``.

    Returns
    -------
    str
        The cleaned definition, e.g. ``"some"``, or ``""`` if no letters
        are left.
    """
    text = EMPTY_PARENS_RE.sub("", text)
    text = re.sub(r"\s{2,}", " ", text).strip(" :;,")
    if re.search(r"[^\W\d_]", text):
        return text
    return ""


def _parse_entries(section: str, query: str) -> list[Entry]:
    """Split an Arabic section into one Entry per etymology and part of speech.

    Parameters
    ----------
    section : str
        Text of the ``==Arabic==`` section.
    query : str
        The word as the user type it, stored in each Entry.

    Returns
    -------
    list of Entry
        One Entry for each part-of-speech heading (Noun, Verb, ...).
    """
    entries: list[dict] = []
    vocalized: str | None = None
    root: tuple[str, ...] | None = None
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
                current = {
                    "pos": title.lower(),
                    "vocalized": vocalized,
                    "root": root,
                    "definitions": [],
                    "template_definitions": [],
                    "headword_checked": False,
                }
            continue

        if line.startswith("{{ar-rootbox"):
            root = _parse_root(line)
            continue

        pr = AR_PR_RE.match(line)
        if pr:
            vocalized = _clean_form(pr.group(1))
            continue

        if current is not None and not current["headword_checked"] and line.startswith("{{ar-"):
            current["headword_checked"] = True
            headword = _parse_headword(line)
            if headword:
                current["vocalized"] = headword
            continue

        if current is not None and line.startswith("# "):
            text = _clean_definition(mwparserfromhell.parse(line[2:]).strip_code().strip())
            if text:
                current["definitions"].append(text)
            else:
                template_text = _template_definition(line[2:])
                if template_text:
                    current["template_definitions"].append(template_text)

    if current is not None:
        entries.append(current)

    return [
        Entry(
            query=query,
            vocalized=c["vocalized"],
            bare=strip_diacritics(c["vocalized"]),
            pos=c["pos"],
            definitions=c["definitions"] or c["template_definitions"],
            root=c["root"],
        )
        for c in entries
        if c["vocalized"] and (c["definitions"] or c["template_definitions"])
    ]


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
        APIError
            If the request times out, the network is unreachable, the API
            answers with another HTTP error, or the response is not valid JSON.
        RateLimitError
            If the API returns a 429 status code (rate limit exceeded).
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
            Arabic word.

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
            Arabic word.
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
            Arabic word.
        pos : str or None, optional
            Keep only entries with this part of speech.

        Returns
        -------
        pandas.DataFrame
            One row per entry, with columns ``query``, ``vocalized``,
            ``bare``, ``pos``, ``definitions`` and ``root``.
        """
        entries = self.lookup(word, pos=pos)
        data = [
            (
                e.query,
                e.vocalized,
                e.bare,
                e.pos,
                "; ".join(e.definitions),
                " ".join(e.root) if e.root else ""
            )
            for e in entries
        ]
        return pd.DataFrame(data, columns=["query", "vocalized", "bare",
                                           "pos", "definitions", "root"])
