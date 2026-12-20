"""Generate static pages. Python 3.10+ and Node 18+, no packages required."""

import json, subprocess, sys, re
from html import escape as e
from pathlib import Path
from urllib.parse import urlsplit

root = Path(__file__).resolve().parents[1]
docs = root.parent.parent / "docs" / "cheshbon"
base = (sys.argv[1] if len(sys.argv) > 1 else "https://sugishun-tech.github.io/cheshbon/").rstrip(
    "/"
) + "/"
u = urlsplit(base)
if (
    u.scheme != "https"
    or not u.hostname
    or u.query
    or u.fragment
    or not re.fullmatch(r"https://[A-Za-z0-9.:_/-]+", base)
):
    raise SystemExit("Use an HTTPS site URL without a query or fragment.")
g = json.loads(
    subprocess.check_output(
        ["node", "-p", "JSON.stringify(require('../../docs/cheshbon/assets/engine.js'))"], cwd=root
    )
)
std = g["tables"]["standard"]


def val(word):
    return sum(std.get(c, 0) for c in word)


def he(word):
    return '<bdi lang="he" dir="rtl">' + e(word) + "</bdi>"


def rosette(size, rx, ry, n, color, width):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-size} {-size} {size * 2} {size * 2}"><g fill="none" stroke="{color}" stroke-width="{width}">'
        + "".join(
            f'<ellipse rx="{rx}" ry="{ry}" transform="rotate({i * 180 / n:.3f})"/>' for i in range(n)
        )
        + "</g></svg>"
    )


(docs / "assets/rosette.svg").write_text(rosette(152, 70, 150, 38, "#9a79c7", 0.62))
(docs / "assets/mark.svg").write_text(rosette(25, 9, 23, 6, "#67429d", 2))
(docs / ".nojekyll").touch()
examples = [
    (
        "love",
        "אהבה",
        "ahava",
        "The noun for love ends in He. The related verb אהב (ahav, “to love”) has only three letters and totals 8. The extra He adds 5.",
        "אחד",
        "one",
        "echad",
        "The word for one begins with the same Aleph. Its last two letters contribute 8 and 4, exactly as much as the last three letters of אהבה.",
    ),
    (
        "peace",
        "שלום",
        "shalom",
        "Shalom can mean peace or well-being and can also be a greeting. The same spelling works for both “hello” and “goodbye.” Vav contributes 6 even though it marks a vowel here.",
        "עשו",
        "Esau",
        "Esav",
        "The final Mem in shalom is worth 40 in standard gematria. Choose Large to count it as 600 instead. That changes the total to 936 and breaks this match.",
    ),
    (
        "life",
        "חיים",
        "chayim",
        "The usual Hebrew noun for life contains two consecutive Yods, both of which count. Its shorter relative חי (chai, “alive”) is the source of the familiar value 18.",
        "חכם",
        "wise",
        "chakham",
        "Both spellings begin with Chet and end with Mem. The two Yods in חיים have the same value as the single Kaf in חכם.",
    ),
    (
        "wisdom",
        "חכמה",
        "chokhma",
        "The spelling חכמה gives 73. The fuller spelling חוכמה inserts a Vav after the first letter, so its value is 79. The choice of spelling matters even though the English translation stays the same.",
        "גמל",
        "camel",
        "gamal",
        "The Gimel and Lamed of גמל contribute 33 together. In חכמה the Chet, Kaf and He also add up to 33. Both words include a Mem worth 40.",
    ),
    (
        "light",
        "אור",
        "or",
        "This spelling refers to light as illumination. For light in the sense of “not heavy,” Hebrew uses קל (kal), which totals 130. Select a Hebrew word in the calculator to change the sense.",
        "רז",
        "secret",
        "raz",
        "The Resh contributes 200 to both words. Aleph and Vav together contribute 7, equal to a single Zayin.",
    ),
    (
        "heart",
        "לב",
        "lev",
        "The two letters of lev are Lamed and Bet. Hebrew also has the longer form לבב (levav) for heart. A second Bet changes 32 to 34.",
        "כבוד",
        "honor",
        "kavod",
        "The four contributions to kavod are 20, 2, 6, and 4. The words have different lengths, yet both sums are 32.",
    ),
    (
        "wine",
        "יין",
        "yayin",
        "This word has two Yods followed by a final Nun. Both Yods count separately. A final Nun has its ordinary value of 50 in the standard method.",
        "סוד",
        "secret",
        "sod",
        "Samekh alone contributes 60. Vav and Dalet supply the remaining 10. With extended final values the Nun changes to 700, while the value of סוד stays at 70.",
    ),
    (
        "grace",
        "חן",
        "chen",
        "Chen can mean grace, favor or charm. The final Nun is counted as 50. In the Large method its value becomes 700 and the word totals 708.",
        "נח",
        "Noah",
        "Noach",
        "The name Noah reverses the two letters of chen. The Nun now appears at the start, so it has its regular shape. Reordering preserves the standard sum.",
    ),
    (
        "truth",
        "אמת",
        "emet",
        "Emet begins with Aleph, the first Hebrew letter, and ends with Tav, the last. Tav alone accounts for 400 of the total. The middle Mem supplies 40.",
        "מת",
        "dead",
        "met",
        "Removing the initial Aleph subtracts one. The resulting word has a different meaning. This example shows why every consonant matters, even a letter worth just 1.",
    ),
    (
        "torah",
        "תורה",
        "Torah",
        "The Hebrew word Torah can be translated as instruction or law. Here it is spelled with four letters. Tav and Resh together supply 600, and Vav and He supply the other 11.",
        "תור",
        "turn, queue",
        "tor",
        "The final He adds 5 to the first three letters. A shorter spelling can be an entirely different word. The calculation alone cannot determine a translation.",
    ),
]
links = "".join(f'<a href="{slug}.html">{slug.capitalize()} ({val(w)})</a>' for slug, w, *_ in examples)
urls = []


def page(file, title, desc, body, kind="Article"):
    home = file == "index.html"
    verification = '<meta name="google-site-verification" content="282HWwFqX5MAEmjMUQXGFlpHvfHdCSs5btSxB52O1vA" />\n' if home else ""
    path = base + ("" if home else file)
    urls.append(path)
    nav = "".join(
        f'<a href="{href}"' + (' aria-current="page"' if file == href else "") + f">{label}</a>"
        for href, label in [
            ("index.html", "Calculator"),
            ("chart.html", "Letter chart"),
            ("guide.html", "Guide"),
        ]
    )
    if home:
        nav += '<button id="history"><i data-icon="history"></i>History</button>'
    schema = {
        "@context": "https://schema.org",
        "@type": kind,
        "name": title,
        "url": path,
        "description": desc,
        "inLanguage": "en-US",
    }
    if home:
        schema.update(
            applicationCategory="EducationalApplication",
            operatingSystem="Any",
            isAccessibleForFree=True,
            offers={"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        )
    else:
        schema.update(headline=title)
        body = "<main><article>" + body + "</article></main>"
    (docs / file).write_text(
        f'''<!DOCTYPE html>
<html lang="en-US">
<head>
{verification}<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | Cheshbon</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{path}">
<meta property="og:title" content="{e(title)} | Cheshbon">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{path}">
<meta property="og:type" content="{"website" if home else "article"}">
<meta property="og:locale" content="en_US">
<meta property="og:site_name" content="Cheshbon">
<meta name="theme-color" content="#67429d">
<link rel="icon" type="image/svg+xml" href="assets/mark.svg">
<link rel="stylesheet" href="assets/style.css">
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
<script src="assets/icons.js" defer></script>
</head>
<body>
<header><div class="bar"><a class="logo" href="index.html"><img src="assets/mark.svg" alt="" width="37" height="37">Cheshbon</a>
<button id="menu" class="icon" aria-expanded="false" aria-label="Navigation" aria-controls="nav"><i data-icon="menu"></i></button>
<nav id="nav" aria-label="Main">{nav}</nav></div></header>
{body}
<footer><div><span>Cheshbon · Hebrew Gematria</span><a href="chart.html">Letter chart</a><a href="guide.html">Guide</a><a href="sources.html">Sources &amp; licenses</a></div></footer>
</body></html>
''',
        encoding="utf-8",
    )


page(
    "index.html",
    "Hebrew Gematria Calculator & Reverse Lookup",
    "Translate English words into Hebrew, calculate gematria in six methods, and find Hebrew words with the same value. See meanings, letter values, and sources.",
    (root / "src/home.html").read_text().replace("%%LINKS%%", links),
    "WebApplication",
)
for slug, w, t, paragraph, w2, en2, t2, note in examples:
    n = val(w)

    def detail(s):
        return " + ".join(str(std[c]) for c in s) + f" = {val(s)}"

    title = f"Gematria of {slug.capitalize()} in Hebrew: {w} = {n}"
    tiles = '<span class="op">+</span>'.join(
        f'<span class="tile"><b lang="he">{c}</b>{std[c]}</span>' for c in w
    )

    def bidi(p):
        return re.sub("[א-ת]+", lambda m: he(m[0]), p)

    other = f"What else adds up to {n}?" if val(w2) == n else "What changes when you remove a letter?"
    page(
        slug + ".html",
        title,
        f"How to calculate the Hebrew value of {slug} ({t}). See why {w} equals {n}, compare it with {w2}, and explore other Hebrew words by number.",
        f"""
<h1>{slug.capitalize()} in Hebrew: {he(w)} = {n}</h1>
<p>The standard gematria of {he(w)} ({t}) is <strong>{n}</strong>. Read the letters from right to left. In that order the calculation is {detail(w)}.</p>
<div class="formula" dir="rtl">{tiles}</div>
<p>{bidi(paragraph)}</p>
<a class="primary" href="index.html#q={slug}&amp;word={w}">Calculate {he(w)}</a>
<h2>{other}</h2>
<p>{he(w2)} ({t2}, “{en2}”) gives {detail(w2)}. {bidi(note)}</p>
<p><a href="index.html#q={n}">Find Hebrew words with a value of {n}</a> or check each letter in the <a href="chart.html">Hebrew gematria chart</a>.</p>
<h2>Other Hebrew word values</h2><div class="linklist">{re.sub(f'<a href="{slug}.html">[^<]+</a>', "", links)}</div>""",
    )
chart = ""
for c in g["alphabet"] + g["finals"]:
    i = (
        g["alphabet"].index(c)
        if c in g["alphabet"]
        else g["alphabet"].index("כמנפצ"[g["finals"].index(c)])
    )
    chart += (
        "<tr><td>"
        + he(c)
        + "</td><td>"
        + ("Final " if c in g["finals"] else "")
        + g["names"][i]
        + "</td>"
        + "".join(f"<td>{values[c]}</td>" for values in g["tables"].values())
        + "<td>"
        + he(g["expanded"][i])
        + "</td></tr>"
    )
page(
    "chart.html",
    "Hebrew Gematria Chart for All 22 Letters and 5 Final Forms",
    "Compare Hebrew letter values for standard, large, ordinal, reduced, Atbash, and Milui gematria. Includes letter names and final forms.",
    f"""
<h1>Hebrew gematria chart</h1><p>Find a letter in the first column and read across for its value in each method. The last five rows are the forms used at the ends of words. Only the Large column gives these forms separate values.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Letter</th><th>Name</th>{"".join("<th>" + x + "</th>" for x in g["methods"].values())}<th>Spelling</th></tr></thead><tbody>{chart}</tbody></table></div>
<h2>How to use the chart</h2><p>For {he("שלום")} (shalom), take Shin, Lamed, Vav and final Mem. The standard column gives 300 + 30 + 6 + 40 = 376. In the Large column only the last number changes, giving 936. In Milui, use the spelling in the last column to check the expanded sum.</p>
<p><a href="guide.html">Compare the six methods</a> or <a href="index.html#q=peace">calculate shalom</a>.</p>""",
)
for name, title, desc in [
    (
        "guide",
        "How Hebrew Gematria Works: Six Methods and Examples",
        "Learn how to choose a Hebrew translation, calculate letter values, reverse a gematria search, and understand the frequency score for each match.",
    ),
    (
        "sources",
        "Hebrew Dictionary Sources and Data Licenses",
        "Where Cheshbon gets Hebrew spellings, English meanings, biblical lemma counts, and modern frequency estimates. Read licensing and attribution details.",
    ),
]:
    page(
        name + ".html", title, desc, (root / f"src/{name}.html").read_text().replace("%%LINKS%%", links)
    )
(docs / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join("<url><loc>" + e(x) + "</loc></url>\n" for x in urls)
    + "</urlset>\n"
)
print(len(urls), "pages for", base)
