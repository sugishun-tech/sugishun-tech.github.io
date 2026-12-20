# General Hebrew lexicon

The adapted data in `entries.json` is by [English Wiktionary contributors](https://en.wiktionary.org/wiki/Category:Hebrew_lemmas), via the [Kaikki Hebrew dictionary](https://kaikki.org/dictionary/Hebrew/), with filtering, editorial additions and corrections for this project. This adapted dictionary is available under the [Creative Commons Attribution-ShareAlike 4.0 International license](https://creativecommons.org/licenses/by-sa/4.0/). See the [license text](https://creativecommons.org/licenses/by-sa/4.0/legalcode), [Kaikki data terms](https://kaikki.org/dictionary/#copyright-and-license) and [Wikimedia terms of use, section 7](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use#7._Licensing_of_Content).

The source URL for each row is `https://en.wiktionary.org/wiki/` followed by the URL-encoded Hebrew headword (spaces as underscores), then `#Hebrew`. The entry history identifies the contributors. For example, see [אהבה](https://en.wiktionary.org/wiki/אהבה#Hebrew) and its [history](https://en.wiktionary.org/w/index.php?title=אהבה&action=history). Preserve this attribution, the per-entry links, the notice of changes and the license when redistributing the data.

Kaikki extracted the October 1, 2026 English Wiktionary dump on October 30, 2026. Its extraction software is described by Tatu Ylonen in *Wiktextract: Wiktionary as Machine-Readable Structured Data*, LREC 2022, pp. 1317–1325.

## Format and coverage

Each UTF-8 JSON row contains four strings in order.

1. A short English gloss. Verbs normally start with “to”.
2. The Hebrew entry title, including letters that may be absent from the vocalized spelling.
3. A romanization, or an empty string when unavailable. Romanization conventions vary by entry.
4. A part-of-speech tag, such as `noun`, `name`, `num` or `verb`.

This snapshot includes 22,526 gloss pairs across 11,130 Hebrew headwords. It covers contemporary and historical usage, names and short expressions. Multiple rows can describe the same spelling. The extraction script omits most inflections, alternate spellings, long definitions, usage notes and senses marked as rare or slang. It shortens and splits some glosses, selects one romanization per entry, supplies selected English aliases and transliterations, and deduplicates by case-insensitive English gloss, spelling and part of speech. This process can lose context. Check the linked full entry when a translation is important.

## Rebuild

The checked-in JSON is ready to use. Python 3.10+ and the standard library suffice for a rebuild. Run this command in the directory containing this README.

```sh
python3 build.py /path/to/kaikki.org-dictionary-Hebrew.jsonl
```

Omit the path to retrieve the [current Kaikki export](https://kaikki.org/dictionary/Hebrew/kaikki.org-dictionary-Hebrew.jsonl). This upstream file changes over time and its download format is deprecated. The original JSONL has SHA-256 `c1c6abf161b8a7ff96922a95bb4ba098373b1e4217cad29b0ca9f002d9394204`. A different snapshot requires `--refresh`. Review its terms and new output, then update the hash, snapshot dates and counts before distributing the update.
