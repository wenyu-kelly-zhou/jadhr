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

