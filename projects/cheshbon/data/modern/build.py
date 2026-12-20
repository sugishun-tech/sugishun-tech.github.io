"""Build concise, reversible English/Hebrew search data. Requires Python 3.10+."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import unicodedata
import urllib.request

HERE = Path(__file__).resolve().parent
SOURCE = "https://kaikki.org/dictionary/Hebrew/kaikki.org-dictionary-Hebrew.jsonl"
SHA256 = "c1c6abf161b8a7ff96922a95bb4ba098373b1e4217cad29b0ca9f002d9394204"
PARTS = {"noun", "verb", "adj", "name", "adv", "prep", "intj", "num", "pron",
         "conj", "particle", "det", "phrase"}
SKIP_TAGS = {"form-of", "alt-of", "misspelling", "morpheme", "abbreviation",
             "obsolete", "archaic", "dated", "rare", "derogatory", "vulgar",
             "slur", "offensive", "slang", "proscribed", "nonstandard", "sarcastic",
             "error-lua-exec", "error-unknown-tag", "no-gloss", "empty-gloss",
             "Harry-Potter"}
# Short labels for the most irregular definitions; preserve the source spelling.
OVERRIDES = {
    ("יהוה", "name"): ["YHWH", "Yahweh", "Jehovah"],
    ("אהיה אשר אהיה", "name"): ["I Am That I Am", "I Am Who I Am"],
    ("רוח", "noun"): ["wind", "spirit", "air", "breath", "soul"],
    ("אל", "name"): ["God", "El"],
    ("תורה", "noun"): ["Torah", "teaching", "instruction", "Pentateuch"],
    ("אלוהים", "name"): ["God"],
    ("עם", "noun"): ["people", "nation"],
    ("מגן דוד", "noun"): ["Star of David", "Magen David", "Shield of David"],
    ("אמן", "intj"): ["amen"],
    ("משכן", "name"): ["Tabernacle"],
    ("שדי", "name"): ["Almighty", "Shaddai"],
    ("ישוע", "name"): ["Yeshua", "Jeshua", "Jesus"],
    ("ישו", "name"): ["Jesus", "Jesus of Nazareth"],
    ("ישו הנוצרי", "name"): ["Jesus Christ", "Jesus of Nazareth"],
    ("יה", "name"): ["Yah", "Jah"],
    ("ארצות הברית", "name"): ["United States", "USA", "United States of America"],
    ("מתמטיקה", "noun"): ["mathematics", "math"],
    ("שכינה", "noun"): ["divine presence", "Shekhinah", "dwelling"],
    ("קבלה", "name"): ["Kabbalah", "oral tradition"],
    ("דעת", "noun"): ["knowledge", "understanding", "mind"],
    ("מלאך", "noun"): ["angel", "messenger"],
    ("חי", "adj"): ["alive", "living", "live", "raw"],
    ("נחש", "noun", "snake"): ["snake", "serpent"],
    ("אהבה", "noun"): ["love", "affection"],
    ("חטא", "noun", "sin"): ["sin", "misdemeanor"],
    ("משה", "name"): ["Moses", "Moshe", "Moishe"],
    ("חן", "noun"): ["grace", "charm", "favor"],
    ("כל עוד", "conj"): ["as long as"],
    ("כבד", "adj"): ["heavy"],
    ("הללויה", "intj"): ["hallelujah", "praise the Lord"],
    ("אינטרנט", "name"): ["Internet"],
    ("מה", "pron"): ["what"],
    ("התעייף", "verb"): ["to get tired", "to become tired"],
    ("ילדה", "noun"): ["girl"],
    ("אביב", "noun"): ["spring"],
    ("אליהו", "name"): ["Elijah", "Elias"],
    ("יהדות", "noun"): ["Judaism"],
    ("יהודי", "noun"): ["Jew"],
    ("חשבון", "noun"): ["arithmetic", "account", "bill", "check", "mathematics"],
    ("שלום", "noun"): ["peace", "well-being", "welfare"],
    ("שלום", "intj"): ["hello", "goodbye"],
    ("בית", "noun", "house"): ["house", "home", "household", "family"],
    ("אל", "noun", "god"): ["god", "deity"],
    ("תודה", "intj"): ["thank you", "thanks"],
    ("אחד", "pron"): ["one"],
    ("אור", "noun"): ["light", "visible light", "light source", "fire"],
    ("ארץ", "noun"): ["land", "country", "Earth", "ground", "soil"],
    ("עץ", "noun"): ["tree", "wood"],
    ("גן", "noun", "A garden"): ["garden"],
    ("שמים", "noun"): ["sky", "heaven", "heavens", "skies"],
    ("ילד", "noun"): ["child", "boy", "son", "kid"],
    ("אב", "noun", "father"): ["father", "ancestor", "progenitor"],
    ("אם", "noun"): ["mother"],
    ("אח", "noun", "brother"): ["brother", "peer", "nurse"],
    ("דאג", "verb"): ["to worry", "to be concerned"],
    ("חסד", "noun"): ["loving-kindness", "kindness", "benevolence", "goodness"],
    ("לב", "noun"): ["heart", "core", "center"],
    ("נפש", "noun"): ["soul", "psyche", "life", "person", "will"],
    ("נצח", "noun"): ["eternity", "splendor", "glory"],
    ("חיים", "noun"): ["life"],
    ("בינה מלאכותית", "noun"): ["artificial intelligence", "AI"],
    ("משיח", "noun"): ["Messiah"],
    ("תשובה", "noun"): ["answer", "response", "repentance", "return"],
    ("חיבה", "noun"): ["affection", "fondness"],
}
FEMININE_NUMERALS = dict(zip("אחת שתיים שלוש ארבע חמש שש שבע תשע עשר".split(),
                              "one two three four five six seven nine ten".split()))
EXTRA_ROMAN = {"מגן דוד": "magén davíd", "אינטרנט": "ínternet", "משכן": "mishkán",
               "ארצות הברית": "artsót habrít", "ישו הנוצרי": "yéshu hanotsrí",
               "ניו יורק": "nyu yórk", "חג המולד": "khag hamolád", "בינה מלאכותית": "biná melakhutít", "אלופו של עולם": "alufó shel olám"}
# Block descriptions, notes, fragments and untranslated boilerplate.
BAD = re.compile(
    r"\b(?:alt|form|spelling|synonym|diminutive|nickname|equivalent|name|surname|meaning|"
    r"female|male|word|formative|letter|prefix|suffix|abbreviation|imperative|"
    r"something|someone|one's|of a|esp|especially|e\.g|generic|usually|used|unclear|"
    r"see|stemming|possible|person's|refers|participle|infinitive|short for|"
    r"such as|possibly|literally|either|archaic|dated|ellipsis|uncertain|"
    r"and so on|related to|relating to|in the phrase|plural|singular|sometimes|"
    r"in particular|referring|chiefly|obsolete|that is|particularly|namely|"
    r"symbol|acronym|contraction|variant|denoting|abbreviated|"
    r"etc|that was|genus of|adjective for|type of|kind of|a masculine|that which|"
    r"rightfully|introduces|ass|thou|thyself|to frightened|to unchild|to figuratively|"
    r"to betrothed|to depressed|to absorbed|to alienated|to devoured|to or|also called|"
    r"have sex|casual sex|ejaculat\w*|sex toy|oral sex|masturb\w*|porn\w*|to sexually|"
    r"shit|fuck\w*|bitch\w*|bastard|cunt|asshole|dick|piss|retarded|"
    r"wanker|idiot|cock|faggot|nigger|whore|slut)\b", re.I)
# Do not suppress correct individual words that happen to be grammatical labels.
EXACT = {"name", "meaning", "name day", "word", "letter", "prefix", "suffix",
         "symbol", "to see", "to form", "form", "to name", "to see to", "to use",
         "singular", "plural", "meaning", "male", "female", "abbreviation", "nickname",
         "infinitive", "synonym", "something", "someone", "possible", "equivalent"}
UPPER = set("English Hebrew French Italian Spanish German Arabic American Russian Chinese "
            "British Persian Israel Israeli Jewish Christian Jewish Muslim Arabic Greek Latin "
            "Friday Saturday Sunday Monday Tuesday Wednesday Thursday January February March "
            "April May June July August September October November December God Torah Bible "
            "Earth Israeli Jewish Hebrew Biblical Messiah Christian Satan Sabbath Shabbat I "
            "Palestinian Roman European Asian African Indian Egyptian Judaism Christmas Christianity Easter Moroccan Palestine".split())


def roman(entry):
    """Prefer contemporary romanizations with an acute stress mark over IPA/Biblical forms."""
    choices = [unicodedata.normalize('NFC', f['form']).strip().replace('’', "'")
               for f in entry.get('forms', []) if 'romanization' in f.get('tags', [])]
    choices = [x for x in choices if re.fullmatch(r"""[\w'"ʿʾ. -]{1,42}""", x)
               and not re.search(r'[\d_א-ת]', x) and re.search('[a-zA-Záéíóú]', x)]
    if entry['word'] in EXTRA_ROMAN:
        return EXTRA_ROMAN[entry['word']]
    return min(choices, key=lambda s: (bool(re.search(r"[^A-Za-záéíóúÁÉÍÓÚ' .\-\"]", s)),
                                      not bool(re.search(r"[áéíóú]", s))), default="")


def clean_frag(text, pos):
    text = text.strip(' .!?')
    text = re.sub(r"^(?:[Aa]n?|[Tt]he) ", "", text)
    if not text or len(text) > 36 or len(text.split()) > 5:
        return ""
    if text.split()[0] not in UPPER and pos != 'name' and text[1:].islower() and not text.startswith("I'"):
        text = text[0].lower() + text[1:]
    if text.lower() not in EXACT and BAD.search(text):
        return ""
    if not re.fullmatch(r"[A-Za-zÀ-ž][A-Za-zÀ-ž' -]*[A-Za-zÀ-ž]|I", text):
        return ""
    if re.search(r'\b(?:and|or|by|in|on|the|of|from|as|for|then|to|were|with|a|an)$', text, re.I) and " " in text and pos != 'verb':
        return ""
    if pos == 'name' and not text[0].isupper():
        return ""
    if pos == 'verb' and not text.startswith('to '):
        return ""
    if pos in {'noun','name'} and text.lower().startswith(('to ', 'and ', 'or ', 'as ', 'in ', 'with ', 'who ', 'that ')):
        return ""
    return text


def labels(gloss, pos):
    # Remove nested qualifiers and long examples; keep short lexical synonyms.
    text = gloss.replace('’', "'").replace('‑','-').replace('–','-').strip()
    if pos == 'name':
        text = re.sub(r"^(?:[Aa] (?:male |female |unisex )?(?:given name|surname)),? ", "", text)
        text = re.sub(r"^equivalent to (?:English |Spanish |German |Arabic )?", "", text)
    while re.search(r'\([^()]*\)', text):
        text = re.sub(r'\([^()]*\)', '', text)
    text = re.split(r'[.:\[\](){}]| — ', text, 1)[0].strip()
    text = " ".join(text.split())
    for index, piece in enumerate(re.split(r"[,;] *", text)):
        if index >= 4 or (index and pos == 'name' and not piece[:1].isupper()):
            break
        if pos == "name" and re.fullmatch(r"[A-Z][a-z]+ (?:and|or) [A-Z][a-z]+", piece):
            if piece not in {"Bosnia and Herzegovina", "Judea and Samaria"}:
                yield piece.split()[0]
                yield piece.split()[-1]
                continue
        if index and pos == 'verb' and text.lower().startswith('to ') and not piece.lower().startswith('to '):
            if text.lower().startswith('to be '):
                break
            piece = "to " + piece
        label = clean_frag(piece, pos)
        if not label:
            break
        yield label


def extract(entry):
    word, pos = entry["word"], entry["pos"]
    if pos not in PARTS or not re.fullmatch(r"[א-ת][א-ת׳״ ־-]{1,29}", word):
        return
    if len(word.split()) > 4 or word.endswith(('־', '-')):
        return
    senses = entry.get("senses")
    if not senses:
        return
    first = (senses[0].get("glosses") or [""])[0]
    if pos == "num" and word in FEMININE_NUMERALS and first.startswith("feminine of"):
        yield FEMININE_NUMERALS[word], word, roman(entry), pos
        return
    if not first or set(entry["senses"][0].get("tags", [])) & {'alt-of', 'form-of', 'misspelling'}:
        return
    tr = roman(entry)
    manual = OVERRIDES.get((word, pos))
    for key, value in OVERRIDES.items():
        if len(key) == 3 and key[:2] == (word, pos) and first.startswith(key[2]):
            manual = value
    if manual:
        for label in manual:
            yield label, word, tr, pos
        return
    seen = set()
    for sense in entry['senses']:
        if SKIP_TAGS.intersection(sense.get("tags", [])):
            continue
        for label in labels((sense.get("glosses") or [""])[0], pos):
            if label.casefold() not in seen:
                seen.add(label.casefold())
                yield label, word, tr, pos
                if len(seen) >= 5:
                    return


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dump", type=Path, nargs="?", help="Kaikki Hebrew JSONL. Downloads to temporary storage if omitted.")
    parser.add_argument("--refresh", action="store_true", help="Allow a different upstream snapshot and print its SHA-256.")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        source = args.dump or Path(tmp) / "he.jsonl"
        if args.dump is None:
            urllib.request.urlretrieve(SOURCE, source)
        with source.open("rb") as stream:
            sha = hashlib.sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                sha.update(chunk)
            digest = sha.hexdigest()
        if digest != SHA256 and not args.refresh:
            sys.exit(f"Snapshot SHA-256 changed to {digest}. Verify the upstream data, then rerun with --refresh.")
        data = {}
        with source.open(encoding="utf-8") as lines:
            for line in lines:
                entry = json.loads(line)
                if entry["lang_code"] != "he":
                    continue
                for row in extract(entry):
                    label, word, tr, pos = row
                    key = (label.casefold(), word, pos)
                    if key not in data or (tr and not data[key][2]):
                        data[key] = row
    rows = sorted(data.values(), key=lambda x: x[1])
    assert len(rows) > 10000 and len({r[1] for r in rows}) > 7000
    for key in [("love","אהבה","noun"), ("peace","שלום","noun"), ("one","אחד","num"),
                ("computer","מחשב","noun"), ("water","מים","noun"), ("to love","אהב","verb"),
                ("artificial intelligence","בינה מלאכותית","noun"), ("truth","אמת","noun"),
                ("amen","אמן","intj"), ("five","חמש","num"), ("dog","כלב","noun"),
                ("thank you","תודה","intj"), ("jesus","ישוע","name"),
                ("worry","דאגה","noun"), ("to worry","דאג","verb")]:
        assert key in data, key
    out = HERE / "entries.json"
    out.write_text(json.dumps(rows, ensure_ascii=False, separators=(',',':')) + "\n", encoding='utf-8')
    print(f"{digest}  {source.name}")
    print(f"{len(rows)} pairs, {len({r[1] for r in rows})} headwords, {sum(bool(r[2]) for r in rows)} with transliteration.")


if __name__ == "__main__":
    main()
