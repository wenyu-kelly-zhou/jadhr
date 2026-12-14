# Changelog

<!--next-version-placeholder-->

## v0.2.0 (14/12/2026)

- Add `to_apkg`: export an Anki deck with a ready-made card layout and Anki's built-in TTS.

## v0.1.2 (14/12/2026)

- Nouns show their own vowels, read from the headword.
- Roots are read per etymology; words with no pronunciation line are no longer skipped.
- Vocalized forms and definitions are cleaner.
- Entries without definitions are dropped.

## v0.1.1 (14/12/2026)

- Definitions written only as templates (e.g. "plural of كِتَاب") are no longer empty.
- Tatoeba sentences are kept only if they contain the whole word.

## v0.1.0 (12/12/2026)

- First release of `jadhr`!
- `WiktionaryClient`: vocalized form, part of speech, definitions and root of Arabic words.
- `TatoebaClient`: example sentences with English translations.
- `CardBuilder` and `to_csv`: build flashcards and export them as CSV for Anki.
