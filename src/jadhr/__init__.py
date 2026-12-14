# read version from installed package
from importlib.metadata import version
__version__ = version("jadhr")

from jadhr.exceptions import (
    JadhrError,
    WordNotFoundError,
    NoArabicSectionError,
    APIError,
    RateLimitError,
)

from jadhr.models import Entry, Sentence, Card

from jadhr.normalize import strip_diacritics

from jadhr.tatoeba import TatoebaClient

from jadhr.wiktionary import WiktionaryClient

from jadhr.builder import CardBuilder

from jadhr.export import to_csv, to_apkg
