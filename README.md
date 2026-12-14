# jadhr

[![ci-cd](https://github.com/wenyu-kelly-zhou/jadhr/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/wenyu-kelly-zhou/jadhr/actions/workflows/ci-cd.yml)
[![Documentation Status](https://readthedocs.org/projects/jadhr/badge/?version=latest)](https://jadhr.readthedocs.io/en/latest/)

jadhr is a Python package that generates vocabulary flashcards for Arabic learners. You give it a list of Arabic words, and it pulls the vocalized spelling, root, meaning, and example sentences from open APIs, then exports the cards as an Anki deck (`.apkg`) with built-in text-to-speech, or as a CSV file.

I'm learning Arabic, and making one good card by hand means going back and forth between a dictionary, a sentence site and Anki. This package automates that process. It also handles two things specific to Arabic: diacritics (tashkeel), which are often missing from search text, and roots, which group related words together.

The core of the package is a client for the Tatoeba API v1 and an Arabic-specific wrapper around the Wiktionary API.

The name comes from the Arabic word جذر, "root".

## Features

- Looks up Arabic words on Wiktionary: vocalized form, part of speech, definitions and root.
- Finds example sentences with English translations on Tatoeba.
- Strips diacritics before searching, but keeps hamza and alef forms.
- Makes one card per entry; filter by part of speech; skips words it cannot find.
- Exports an Anki deck (`.apkg`) with a ready-made card layout and Anki's built-in TTS.
- Also exports a CSV file. Both formats tag each card with its root.
- Returns pandas DataFrames as well.


## Installation

jadhr is published on TestPyPI.

```bash
pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ jadhr
```

## API keys
No API key is needed.
- Tatoeba API v1: public, read only
- Wiktionary (MediaWiki Action API): public. Wikimedia asks every request to send a descriptive `User-Agent`; jadhr sets one automatically, and users can pass their own with the user_agent argument.


## Usage

### Build flashcards from a word list

```python
from jadhr import CardBuilder, to_apkg, to_csv

builder = CardBuilder()
cards = builder.build(["كتاب", "قلم", "بيت"])

to_apkg(cards, "arabic_cards.apkg")
to_csv(cards, "arabic_cards.csv")
print(builder.skipped)   # words that could not be found, with the reason
```

`build` returns one card per Wiktionary entry, so a word with several readings or parts of speech gives several cards, and each card gets at most one example sentence.

Keep only one part of speech:

```python
cards = builder.build(["كتب"], pos="noun")
```

Get a DataFrame instead:

```python
df = builder.build_df(["كتاب", "قلم"])
```

### Use the clients directly

```python
from jadhr import TatoebaClient, WiktionaryClient

entries = WiktionaryClient().lookup("كتب")
sentences = TatoebaClient().search_sentences("كتاب", max_results=3)
```

`lookup` returns a list of `Entry` objects, one per etymology and part of speech, and `search_sentences` returns a list of `Sentence` objects that have an English translation. `lookup_df` and `search_sentences_df` return the same results as pandas DataFrames.

### Import into Anki

Double-click the `.apkg` file, or choose **File → Import** in Anki. The cards come with their own layout: the vocalized word and a play button on the front; part of speech, definitions, root and an example sentence on the back.

<p>
  <img src="https://raw.githubusercontent.com/wenyu-kelly-zhou/jadhr/main/docs/images/card_front.png" alt="Front of a jadhr card in Anki" width="300">
  <img src="https://raw.githubusercontent.com/wenyu-kelly-zhou/jadhr/main/docs/images/card_back.png" alt="Back of a jadhr card in Anki" width="300">
</p>

The play button uses Anki's built-in text-to-speech (Anki 2.1.20 or later) and reads the vocalized word:

- On macOS and iOS, it uses the system's Arabic voice. If there is no sound, download an Arabic voice in the system settings.
- On Linux, install a TTS add-on first.
- Pass `tts=False` to leave text-to-speech out, and `deck_name="..."` to name the deck.

Search `tag:root::ك-ت-ب` in Anki's browser to see all words from the same root.

To use the CSV file instead, choose **File → Import**, set the field separator to **comma**, map the columns to your own note type, and map the `tags` column to **Tags**.


## Limitations and plans

Current limitations:
- Example sentences are not matched to a specific meaning or part of speech
    - e.g. عَيَّنَ "to appoint" may get a sentence about an eye (عين).
- Pages with an unusual layout may be parsed incompletely.
- Example sentences must contain the word itself; forms with attached pronouns are skipped
    - e.g. كتابها "her book"

Planned:
- List other words from the same root (`words_from_root`).
- Optional cloud TTS / real recordings.

## Documentation

Full documentation, including the API reference and a worked example, is at <https://jadhr.readthedocs.io/en/latest/>.

## Development

```bash
$ uv sync                       # create .venv and install the package with its dev and docs groups
$ uv run pytest                 # run the tests
$ uv run make html -C docs      # build the documentation
$ uv build                      # build the sdist and wheel into dist/
```


## Contributing

Interested in contributing? Check out the contributing guidelines. Please note that this project is released with a Code of Conduct. By contributing to this project, you agree to abide by its terms.

## License

`jadhr` was created by Wenyu Zhou. It is licensed under the terms of the MIT license.

## Credits

`jadhr` was created with [`cookiecutter`](https://cookiecutter.readthedocs.io/en/latest/) and the `qmss-pkgs-cookiecutter` [template](https://github.com/QMSS-G5072-2026/qmss-pkgs-cookiecutter), a uv-based fork of [`py-pkgs-cookiecutter`](https://github.com/py-pkgs/py-pkgs-cookiecutter).
