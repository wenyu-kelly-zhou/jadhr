"""Custom exceptions raised by jadhr.

All exceptions come from :class:`JadhrError`, so a user can catch
every jadhr-specific error with a single ``except JadhrError``.
"""

class JadhrError(Exception):
    """Base class for all exceptions raised by jadhr."""


class WordNotFoundError(JadhrError):
    """Raised when Wiktionary has no page for a word.

    Parameters
    ----------
    word : str
        The word that is looked up.
    """

    def __init__(self, word: str) -> None:
        self.word = word
        super().__init__(f"No Wiktionary page found for {word!r}.")


class NoArabicSectionError(JadhrError):
    """Raised when a Wiktionary page exists but does not have Arabic section.

    Parameters
    ----------
    word : str
        The word that is looked up.
    """

    def __init__(self, word: str) -> None:
        self.word = word
        super().__init__(f"The Wiktionary page for {word!r} has no Arabic entry.")


class APIError(JadhrError):
    """Raised when a request to an external API fails.

    Parameters
    ----------
    service : str
        Name of the API, e.g. ``"Tatoeba"`` or ``"Wiktionary"``.
    message : str
        What went wrong.
    status_code : int or None, optional
        HTTP status code, if the server answered.
    """

    def __init__(self, service: str, message: str, status_code: int | None = None) -> None:
        self.service = service
        self.message = message
        self.status_code = status_code
        super().__init__(f"{service} API error: {message}")


class RateLimitError(APIError):
    """Raised when an API answers with HTTP 429 (too many requests)."""
