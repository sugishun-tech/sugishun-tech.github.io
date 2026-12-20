# Biblical lemma counts

Original work of the Open Scriptures Hebrew Bible available at https://github.com/openscriptures/morphhb

The Open Scriptures Hebrew Bible Project provides lemma and morphology annotations under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The underlying Westminster Leningrad Codex text is in the public domain. See the [source license](https://github.com/openscriptures/morphhb/blob/db6c5c9b46b8f39346f10915ddb1a70dcd429901/LICENSE.md). The transformed counts and metadata here retain CC BY 4.0.

## Rebuild

Run `python3 data/frequency/build.py` from the project root with Python 3.8 or later. The standard library script downloads the [pinned source archive](https://codeload.github.com/openscriptures/morphhb/zip/db6c5c9b46b8f39346f10915ddb1a70dcd429901) and checks the SHA-256 of the 39 source XML documents. To use a local copy, add its ZIP path as the only argument. The website uses built data and requires no access to the archive.

## Transformation

- Count the 305,507 word tokens that are direct children of verses. Include the written text (ketiv) and omit readings inside notes (including qere) to avoid double counting.
- Drop 5,951 tokens with no numeric Strong’s lemma and 800 nonfinal portions of compound lemmas marked with a trailing plus. Strip attached prefixes and collapse lettered subentries into the same Strong’s number.
- The remaining 298,756 occurrences map to 8,632 distinct Strong’s IDs in `frequencies.json`. The count for a lemma includes its inflections. It does not measure the number of literal matches for a spelling, distinct verses, or usage in modern speech. An absent ID means no counted occurrence under this procedure.
- For each ID, `metadata.json` supplies an array of language code (H for Hebrew or A for Aramaic), broad part of speech, first OSIS reference in the book order declared by the script, and number of distinct books. Language and part of speech are the most frequent joint analysis based on the [OSHB morphology tags](https://hb.openscriptures.org/parsing/HebrewMorphologyCodes.html). Ties use first occurrence. A single label can conceal alternate senses and grammatical functions.

For example, `H160` has 40 counted occurrences in 14 books. `H1008` has 72 occurrences, counting a multiword Bethel as a single lemma.
