# Cheshbon

A static Hebrew gematria calculator and reverse dictionary for English speakers. It runs locally, including when opened from disk. There are no runtime dependencies, analytics, remote fonts, translation services, or API keys.

## Local preview and deployment

Run commands from `projects/cheshbon/`. Open `../../docs/cheshbon/index.html` directly or run
`python3 -m http.server 8000 --directory ../../docs` and visit http://localhost:8000/cheshbon/.

Publish the repository's existing Pages root at https://sugishun-tech.github.io/.
The calculator lives at https://sugishun-tech.github.io/cheshbon/.
Regeneration requires Python 3.10+ and Node.js 18+.

- `love` selects אהבה, value 13. Click the Hebrew word to change the translation. Click a result for other meanings and sources.
- `light` lets you compare illumination (אור, 207) with light in weight (קל, 130).
- `שלום` gives 376 in Standard and 936 in Large. Vowel points and cantillation are ignored.
- `13` lists 23 matching spellings, including the starting word if applicable.
- `love + one` and `376 - 13` combine terms. Use spaces around a minus sign. Use Hebrew to force a particular spelling.

## Search and scoring

The included data has 14,708 distinct Hebrew spellings, including names and multiword expressions, with 30,715 source or editorial rows before grouping senses. There are overlapping meanings. English lookup uses a dictionary index, selected editorial preferences and a word-in-gloss fallback. It cannot translate arbitrary sentences. Shortened glosses and different systems of romanization can be ambiguous.

The weights default to 45 for modern spelling frequency, 35 for biblical lemma counts and 20 for dictionary coverage. Ranking settings are relative. The displayed integer is the rounded weighted mean on a 0–100 scale. Counts cover all senses of a spelling, including homographs. The details view displays those senses separately. Filters change the visible headwords and primary meaning, leaving the spelling's score unchanged. See `../../docs/cheshbon/guide.html` for the exact formula. A numerical match does not establish a linguistic or theological connection.

## Editing and verification

- Edit the calculator in `../../docs/cheshbon/assets/app.js`, `engine.js`, `icons.js` and `style.css`. These files are deployed as written.
- Edit page templates and word examples in `src/`. Run `python3 src/pages.py` to regenerate the 14 pages, the two vector ornaments and the sitemap. The guide, letter chart, and examples work without JavaScript. Hash-based search states intentionally share the calculator's canonical URL.
- Edit editorial entries in `data/preferred.tsv` (Hebrew, romanization, English gloss, part of speech) or refresh the source extracts using the READMEs under `data/`. The default spelling of selected English queries is set in the preferred mapping in `engine.js`.
- To rebuild only the dictionary, install `wordfreq==3.1.1` in a virtual environment and run `python3 src/combine.py`. This writes `../../docs/cheshbon/assets/words.js`. The shipped extract needs no rebuild.
- To run browser tests, install Playwright for Python and its Chromium browser, or point `CHROMIUM_PATH` at an existing compatible Chromium executable.

```sh
node tests/check.js
python3 tests/seo.py
python3 tests/browser.py
```

## Credits and reuse

Keep `../../docs/cheshbon/sources.html`, the per-entry links, the notices in `../../docs/cheshbon/assets/`, and the data READMEs when redistributing. The combined dictionary is licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). That data license does not cover the application code.

- English Wiktionary contributors, via [Kaikki](https://kaikki.org/dictionary/Hebrew/), CC BY-SA 4.0. Filtered entries, shortened glosses, editorial additions and transliterations.
- Original work of the Open Scriptures Hebrew Bible available at https://github.com/openscriptures/morphhb. [Open Scriptures Hebrew Bible Project](https://github.com/openscriptures/HebrewLexicon), CC BY 4.0. Adapted Strong’s and Brown–Driver–Briggs dictionary entries and aggregated biblical counts.
- Robyn Speer’s [wordfreq](https://github.com/rspeer/wordfreq) data, CC BY-SA 4.0. Normalized estimates for Hebrew spellings. See `../../docs/cheshbon/assets/wordfreq-notices.txt` for the contributing collections and full citations.
- Inter, Source Serif 4 and Frank Ruhl Libre from Google Fonts. Local WOFF2 subsets, SIL Open Font License 1.1. See the corresponding license files.
