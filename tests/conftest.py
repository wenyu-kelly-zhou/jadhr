import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def tatoeba_kitab():
    """Real Tatoeba response for كتاب (10 sentences, 4 with English)."""
    with open(FIXTURES / "tatoeba_kitab.json", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def tatoeba_empty():
    """Real Tatoeba response for empty search."""
    with open(FIXTURES / "tatoeba_empty.json", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def wiktionary_kitab():
    """Real Wiktionary response for كتاب."""
    with open(FIXTURES / "wiktionary_kitab.json", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def wiktionary_ktb():
    """Real Wiktionary response for كتب."""
    with open(FIXTURES / "wiktionary_ktb.json", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def wiktionary_missing():
    """Real Wiktionary response for missing term."""
    with open(FIXTURES / "wiktionary_missing.json", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def wiktionary_no_arabic():
    """Real Wiktionary response for word without Arabic."""
    with open(FIXTURES / "wiktionary_no_arabic.json", encoding="utf-8") as f:
        return json.load(f)
