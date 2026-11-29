# jadhr
 
> **Status: work in progress.** The design is planned, and the code is on its way.
 
**jadhr** (جذر, "root") is a Python package that turns a list of Arabic words into ready-to-study flashcards.
 
Making good Arabic flashcards by hand is slow. For every word you have to look up its meaning and root, find an example sentence, and get audio for listening practice. jadhr does this for you by combining a few free, open sources:
 
- 📖 **Dictionary data**: meanings, part of speech, and roots from [Wiktionary](https://www.wiktionary.org/)
- 💬 **Example sentences**: real sentences from [Tatoeba](https://tatoeba.org/)
- 🔊 **Audio**: pronunciation generated with text-to-speech
## Planned features
 
- Look up Arabic words and collect their dictionary information
- Add example sentences and audio to each card
- Export to **Anki** (main output) as well as **CSV** for other tools
## Installation
 
Not on PyPI yet. Once it's released:
 
```bash
pip install jadhr
```
 
## Usage (planned)
 
```python
import jadhr
 
cards = jadhr.make_cards(["كتاب", "مدرسة"])
cards.to_anki("my_arabic_deck.apkg")
cards.to_csv("my_arabic_deck.csv")
```
 
*This API is a sketch and may change.*
 
## Roadmap
 
- [ ] Wiktionary client: meanings, part of speech, roots
- [ ] Tatoeba client: example sentences
- [ ] Text-to-speech audio
- [ ] Anki and CSV export
- [ ] Tests and documentation
- [ ] First release on PyPI
## Why I'm building this
 
I'm learning Arabic as a beginner, and I learn best visually. I wanted flashcards that come with the root, a real sentence, and audio, without hours of copying and pasting. jadhr is also my final project for *Modern Data Structures* (QMSS GR5072) at Columbia.
 
## Data and credits
 
Dictionary data comes from Wiktionary (CC BY-SA), and example sentences come from Tatoeba (CC BY). Cards made with jadhr keep their source attribution.
 
## Author
 
[Wenyu (Kelly) Zhou](https://github.com/wenyu-kelly-zhou)
 
