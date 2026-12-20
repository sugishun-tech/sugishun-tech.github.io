"""Generate the offline lexicon from local source extracts. Requires wordfreq 3.1.1."""

import json, re
from pathlib import Path
from collections import defaultdict
from wordfreq import zipf_frequency

base = Path(__file__).resolve().parents[1]
data = base / "data"


def read(name):
    return json.loads((data / name).read_text(encoding="utf-8"))


forms = defaultdict(list)


def add(w, *sense):
    word = re.sub(r"[^א-ת׳״' -]", "", w.replace("־", " ")).strip()
    word = re.sub(" +", " ", word)
    assert re.search("[א-ת]", word), w
    if sense not in forms[word]:
        forms[word].append(sense)


for line in (data / "preferred.tsv").read_text().splitlines():
    w, t, g, p = line.split("\t")
    add(w, t, p, g, "C")
for g, w, t, p in read("modern/entries.json"):
    add(w, t, p, g)
counts = read("frequency/frequencies.json")
for id, w, g, t, p in read("lexicon/entries.json"):
    add(w, t, p, g, id, counts.get(id, 0), w)
rows = [
    [w, round(100 * zipf_frequency(w, "he")) if " " not in w else 0, senses]
    for w, senses in sorted(forms.items())
]
(base.parent.parent / "docs/cheshbon/assets/words.js").write_text(
    "// CC BY-SA 4.0. See sources.html for attribution.\nconst WORDS="
    + json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    + ";\n"
)
print(len(rows), "headwords,", sum(map(lambda r: len(r[2]), rows)), "senses")
