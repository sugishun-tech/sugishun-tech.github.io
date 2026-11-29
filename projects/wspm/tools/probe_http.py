#!/usr/bin/env python3
"""One bounded, unauthenticated HTTP(S) GET; emit metadata, never the body."""

import argparse
import hashlib
import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser


class PageMetadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_title = False
        self.title = []
        self.script_hosts = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title":
            self.in_title = True
        if tag == "script" and attrs.get("src"):
            host = urllib.parse.urlsplit(attrs["src"]).hostname
            if host:
                self.script_hosts.add(host)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)


def probe(url, timeout=15, max_bytes=262144):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("https", "http") or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Provide an HTTP(S) URL without embedded credentials")
    result = {
        "url": url, "observed_at": datetime.now(timezone.utc).isoformat(),
        "method": "bounded unauthenticated GET",
        "limitations": [
            "A successful HTTP response does not verify all service functions.",
            "JavaScript is not executed; browser rendering is not verified.",
            "A single failed request does not establish service discontinuation.",
        ],
    }
    request = urllib.request.Request(url, headers={"User-Agent": "WSPM-readonly-check/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = response.read(max_bytes + 1)
            result.update({
                "http_status": response.status,
                "final_url": response.url,
                "content_type": response.headers.get("Content-Type", ""),
                "truncated": len(data) > max_bytes,
                "bytes_read": min(len(data), max_bytes),
                "sha256_of_read_prefix": hashlib.sha256(data[:max_bytes]).hexdigest(),
            })
            if "html" in result["content_type"].lower():
                charset = response.headers.get_content_charset() or "utf-8"
                parser = PageMetadata()
                parser.feed(data[:max_bytes].decode(charset, errors="replace"))
                result["title"] = "".join(parser.title).strip()[:250]
                result["external_script_hosts"] = sorted(parser.script_hosts)
            result["result"] = "response_received"
    except urllib.error.HTTPError as exc:
        result.update({"result": "http_error", "http_status": exc.code})
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        result.update({"result": "inconclusive", "error_type": type(exc).__name__})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    args = parser.parse_args()
    print(json.dumps(probe(args.url), ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
