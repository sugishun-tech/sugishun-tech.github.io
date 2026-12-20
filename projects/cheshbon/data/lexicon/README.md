# Biblical Hebrew lexicon

This extract credits the [Open Scriptures Hebrew Bible Project](https://github.com/openscriptures/HebrewLexicon). Its digital edition uses [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). Brown–Driver–Briggs and Strong’s original dictionary texts are public domain. The adapted extract in `entries.json` retains CC BY 4.0.

## Contents

Each JSON row contains a Strong’s ID, pointed Hebrew, short English glosses separated by commas, a transliteration, and a broad grammatical category. A row may represent multiple senses or a compound expression. Several rows can share a consonantal spelling.

The build keeps 7,991 IDs from `HebrewStrong.xml`. It excludes entries marked Aramaic and requires a Hebrew-section cross-reference in `LexicalIndex.xml`, except for H2007. It preserves the Strong’s consonantal spelling for calculations. Where possible the Hebrew pointing and scholarly transliteration come from the lexical index, with Strong’s forms as a fallback. Transliteration conventions therefore vary. For H3068 and H3069 the label YHWH represents the consonants.

The build combines selected lexical index glosses with short definitions from `BrownDriverBriggs.xml`. It normalizes variants and punctuation, condenses categories, and supplies editorial English glosses for common searches and incomplete or ambiguous source entries. These are search aids. For a translation in context, check the underlying lexical entry and verse.

## Rebuild

Run `python3 build.py` from this directory. The script uses the standard library and verifies SHA-256 checksums of the three XML files from [revision 21c9add](https://github.com/openscriptures/HebrewLexicon/tree/21c9add13bc727d3a951361778e97e3ff7afd1ce). For an offline build, add `--source-dir /path/to/HebrewLexicon` with that revision checked out. The distributed search data is ready to use.
