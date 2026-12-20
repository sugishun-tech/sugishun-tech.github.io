#!/usr/bin/env python3
"""Build reproducible Strong's lemma counts and summary tags from OSHB.

Run python3 data/frequency/build.py [<path to pinned morphhb zip>].
Uses only the Python standard library and writes beside this file.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.request import urlopen
from xml.etree import ElementTree
from zipfile import ZipFile

REVISION = "db6c5c9b46b8f39346f10915ddb1a70dcd429901"
URL = "https://codeload.github.com/openscriptures/morphhb/zip/" + REVISION
# Hash file contents in alphabetical order, independent of ZIP timestamps.
DIGEST = "9ca2ffb2827a97d518d42ed5c0a770457dc92415f43be1d644062f27d4985417"
BOOKS = """Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs
           1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam
           Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag
           Zech Mal""".split()
POS = {
    "A": "adjective", "Ac": "numeral", "Ao": "numeral", "C": "conjunction",
    "D": "adverb", "N": "noun", "Np": "proper noun", "P": "pronoun",
    "R": "preposition", "T": "particle", "V": "verb",
}
ROOT = Path(__file__).resolve().parent


def read_books(archive):
    with ZipFile(archive) as source:
        files = {Path(f).stem: f for f in source.namelist()
                 if "/wlc/" in f and f.endswith(".xml") and Path(f).stem in BOOKS}
        digest = sha256()
        for name in sorted(BOOKS):
            digest.update(source.read(files[name]))
        if digest.hexdigest() != DIGEST:
            raise ValueError(f"Expected the XML files from OSHB revision {REVISION}")
        for name in BOOKS:
            yield name, ElementTree.fromstring(source.read(files[name]))


def build(archive):
    counts = Counter()
    analyses = defaultdict(Counter)
    books = defaultdict(set)
    first = {}
    for name, book in read_books(archive):
        for verse in book.findall(".//{*}verse"):
            # Direct children only: count ketiv, not a second reading in a note.
            for word in verse.findall("{*}w"):
                stem = word.attrib["lemma"].rsplit("/", 1)[-1]
                # A trailing + indicates a nonfinal part of a compound lemma.
                if stem.endswith("+") or stem.isalpha():
                    continue
                match = re.fullmatch(r"(\d+)(?: [a-z])?", stem)
                if not match:
                    raise ValueError(f"Unexpected lemma {stem!r}")
                num = int(match[1])
                counts[num] += 1
                books[num].add(name)
                first.setdefault(num, verse.attrib["osisID"])
                morph = word.attrib["morph"]
                # Skip affixed pronouns etc. on the right of the lexical stem.
                tag = next(tag for tag in reversed(morph[1:].split("/"))
                           if not tag.startswith("S"))
                pos = POS.get(tag[:2], POS[tag[0]])
                analyses[num][morph[0], pos] += 1
    if len(counts) != 8632 or sum(counts.values()) != 298756:
        raise ValueError("OSHB count regression")
    frequencies, metadata = {}, {}
    for num in sorted(counts):
        key = f"H{num}"
        frequencies[key] = counts[num]
        (lang, pos), _ = analyses[num].most_common(1)[0]
        metadata[key] = [lang, pos, first[num], len(books[num])]
    for name, data in [("frequencies", frequencies), ("metadata", metadata)]:
        (ROOT / f"{name}.json").write_text(
            json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{sum(counts.values()):,} lemma occurrences across {len(counts):,} IDs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path)
    args = parser.parse_args()
    if args.archive:
        build(args.archive)
    else:
        with urlopen(URL, timeout=120) as response:
            build(BytesIO(response.read()))
