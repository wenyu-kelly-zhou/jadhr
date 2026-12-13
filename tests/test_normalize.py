import pytest

from jadhr import strip_diacritics

def test_strip_diacritics_removes_tashkeel():
    text = "كِتَاب"
    result = strip_diacritics(text)
    assert result == "كتاب"


def test_strip_diacritics_removes_shadda_tanwin():
    text = "مُدَرِّسٌ"
    result = strip_diacritics(text)
    assert result == "مدرس"


def test_strip_diacritics_removes_superscript_alef():
    text = "هٰذَا"
    result = strip_diacritics(text)
    assert result == "هذا"


def test_strip_diacritics_keep_hamza():
    text = "أَكَلَ"
    result = strip_diacritics(text)
    assert result == "أكل"


def test_strip_diacritics_combine_hamza():
    text = "\u0627\u0654"
    result = strip_diacritics(text)
    assert result == "\u0623"


def test_strip_diacritics_removes_tatweel():
    text = "كتـــاب"
    result = strip_diacritics(text)
    assert result == "كتاب"


def test_strip_diacritics_blank():
    text = ""
    result = strip_diacritics(text)
    assert result == ""
