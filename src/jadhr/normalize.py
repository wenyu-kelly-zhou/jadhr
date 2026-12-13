"""Normalization functions for Arabic text. Used for search and comparison.

Keep different writing of hamza and alef because they are not always interchangeable.
Remove diacritics because they are not always present in the source text.

"""

import re
import unicodedata

# tashkeel, superscript alef, tatweel
_DIACRITICS = re.compile(r"[\u064B-\u0652\u0670\u0640]")


def strip_diacritics(text: str) -> str:
    """Remove diacritics (tashkeel, superscript alef, tatweel) from Arabic text.

    Parameters
    ----------
    text : str
        Arabic text.

    Returns
    -------
    str
        Arabic text without diacritics.

    Examples
    --------
    >>> strip_diacritics("كِتَاب")
    'كتاب'
    """
    text = unicodedata.normalize("NFC", text)
    return _DIACRITICS.sub("", text)
