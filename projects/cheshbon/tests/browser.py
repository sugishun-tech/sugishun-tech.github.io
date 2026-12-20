"""Run with Playwright Chromium. Set CHROMIUM_PATH to override the executable."""

import functools, http.server, os, threading
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[3] / "docs"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


http = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=root))
threading.Thread(target=http.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{http.server_port}/cheshbon/"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None)
    page = b.new_page(
        viewport={"width": 1366, "height": 900}, permissions=["clipboard-read", "clipboard-write"]
    )
    page.set_default_timeout(3000)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("requestfailed", lambda req: errors.append(req.url))
    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
    L = page.locator

    def width():
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), page.url

    def total(n):
        expect(L(".total strong")).to_have_text(str(n), timeout=2500)

    def run(q, n):
        L("#q").fill(q)
        L("#q").press("Enter")
        total(n)

    page.goto(base)
    total(13)
    expect(L(".result").first).to_contain_text("Echad")
    L("#translate").click()
    L("[data-opt]").filter(has_text="לאהוב").click()
    total(44)
    run("light", 207)
    L("#translate").click()
    L("[data-opt]").filter(has_text="קל").first.click()
    total(130)
    run("love + one", 26)
    run("376 - 13", 363)
    run("13", 13)
    L("#more").click()
    assert L(".result").count() == int(L(".count").inner_text())
    L(".result").first.click()
    expect(L("#panel")).to_contain_text("H259")
    L("#use").click()
    expect(L("#q")).to_have_value("אחד")
    run("שָׁלוֹם", 376)
    for m, n in [
        ("gadol", 936),
        ("katan", 16),
        ("ordinal", 52),
        ("atbash", 112),
        ("milui", 527),
        ("standard", 376),
    ]:
        L("#method").select_option(m)
        total(n)
    L("#rank").click()
    L("#scope").select_option("bible")
    L("#names").uncheck()
    for i in range(3):
        L("#w" + str(i)).press("Home")
    expect(L(".score").first).to_have_text("0")
    page.reload()
    total(376)
    expect(L(".score").first).to_have_text("0")
    L("#rank").click()
    L("#reset").click()
    L("#sort").click()
    scores = list(map(int, L(".score").all_inner_texts()))
    assert scores == sorted(scores) and scores[-1] > 0
    L("#reset").click()
    L("#rank").click()
    L("#share").click()
    page.wait_for_timeout(100)
    assert "q=" in page.evaluate("navigator.clipboard.readText()")
    L("#history").click()
    expect(L("#panel")).to_contain_text("light")
    L("#forget").click()
    L("#q").fill("wis")
    L("#s0").wait_for()
    L("#q").press("ArrowDown")
    L("#q").press("Enter")
    expect(L("#suggest")).to_be_hidden()
    L("#q").fill("xzzzzzzzzzz")
    L("#q").press("Enter")
    expect(L(".notice")).to_contain_text("No result")
    run("999999", 999999)
    expect(L(".empty")).to_be_visible()
    for w in [320, 390, 701, 768, 1366]:
        page.set_viewport_size({"width": w, "height": 860})
        run("love", 13)
        width()
        L("#clear").click()
        L("#key").click()
        for c in "שלום":
            L("#keyboard button").get_by_text(c, exact=True).click()
        L("#keyboard").get_by_text("Done").click()
        L("#form .primary").click()
        total(376)
        width()
        run("א" * 150, 150)
        width()
        run("wisdom", 73)
        width()
    for file in sorted((root / "cheshbon").glob("*.html")):
        page.set_viewport_size({"width": 360, "height": 860})
        page.goto(base + file.name)
        page.evaluate("document.fonts.ready")
        width()
        assert L("h1").count() == L("link[rel=canonical]").count() == 1
        assert page.evaluate(
            "!!JSON.parse(document.querySelector('script[type=\"application/ld+json\"]').textContent).name"
        )
        for a in L("a[href]").evaluate_all('(aa)=>aa.map(a=>a.getAttribute("href").split("#")[0])'):
            if a and ":" not in a:
                assert (file.parent / a).exists(), a
    page.goto((root / "cheshbon/index.html").as_uri())
    total(13)
    run("peace", 376)
    assert not errors, errors
    b.close()
    print("Browser checks passed.")
http.shutdown()
