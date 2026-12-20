"""Check the canonical graph, metadata, and local file references without a web server."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import json
import xml.etree.ElementTree as ET

docs = Path(__file__).resolve().parents[3] / "docs" / "cheshbon"
urls = [x.text for x in ET.parse(docs / "sitemap.xml").findall(".//{*}loc")]
base = urls[0]
files = sorted(docs.glob("*.html"))
assert set(urls) == {base if f.name == "index.html" else base + f.name for f in files}
assert len(urls) == len(files)
assert base.startswith("https://") and base.endswith("/")


class Audit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.values = {"title": "", "script": "", "h1": ""}
        self.current = None

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        self.tags.append((tag, d))
        if tag in self.values:
            self.current = tag
        for key in ["href", "src"]:
            if key in d:
                target = urlsplit(d[key])
                if not target.scheme and target.path:
                    assert (docs / target.path).exists(), d

    def handle_endtag(self, tag):
        if self.current == tag:
            self.current = None

    def handle_data(self, data):
        if self.current:
            self.values[self.current] += data

    def single(self, tag, **kw):
        matches = [d for t, d in self.tags if t == tag and all(d.get(k) == v for k, v in kw.items())]
        assert len(matches) == 1, (tag, kw)
        return matches[0]


titles = set()
descs = set()
for file in files:
    p = Audit()
    p.feed(file.read_text(encoding="utf-8"))
    p.single("html", lang="en-US")
    p.single("h1")
    p.single("title")
    assert p.values["h1"].strip()
    titles.add(p.values["title"])
    desc = p.single("meta", name="description")["content"]
    descs.add(desc)
    url = base if file.name == "index.html" else base + file.name
    assert p.single("link", rel="canonical")["href"] == url
    assert p.single("meta", property="og:url")["content"] == url
    schema = json.loads(p.values["script"])
    assert schema["url"] == url and schema["description"] == desc
assert len(titles) == len(descs) == len(files)
print("Passed local links, metadata, JSON-LD and sitemap for", len(files), "pages.")
