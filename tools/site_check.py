"""Browser smoke and parity tests for the offline and project Pages layouts."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from urllib.parse import urlsplit
from xml.etree import ElementTree
from pathlib import Path
import subprocess
import tempfile
from threading import Thread

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT/"applications/forgetproof"
SHOTS = APP/".build/site"
DATA = json.loads((APP/"research/validation_results.json").read_bytes())
SIZES = [(375,812), (390,844), (768,1024), (1280,800), (1440,900), (1920,1080)]


def native_result(path, raw):
    if path.read_bytes() != path.with_suffix(".verdict").read_bytes():
        raise RuntimeError("Missing matching verdict")
    return subprocess.check_output([path], input=raw, timeout=5)


def exercise(page, native):
    loc = page.locator
    press = lambda selector: loc(selector).press("Enter")
    page.keyboard.press("Tab")
    expect(loc(".skip")).to_be_focused()
    assert loc(".skip").evaluate("e=>getComputedStyle(e).outlineStyle") != "none"
    for href in loc("a").evaluate_all("links=>links.map(a=>a.getAttribute('href'))"):
        if href.startswith("#"):
            expect(loc(href)).to_have_count(1)
        elif not urlsplit(href).scheme:
            assert (ROOT/"docs"/urlsplit(href).path).is_file(), href
        elif "/blob/main/" in href:
            assert (ROOT/href.split("/blob/main/")[1]).is_file(), href
        else:
            assert href == "https://github.com/Manish0Jha/forgetproof"
    assert page.evaluate("[...document.images].every(i=>i.naturalWidth>0)")
    assert not page.evaluate("document.documentElement.scrollWidth>innerWidth")
    brand = loc("header .brand").bounding_box()
    nav = loc("nav").bounding_box()
    assert (brand["x"] + brand["width"] + 10 <= nav["x"] or
            brand["y"] + brand["height"] + 6 <= nav["y"])
    assert brand["x"] + brand["width"] + 10 <= loc(".find").bounding_box()["x"]
    for i, expected in enumerate(("No more", "both deny", "both allow", "$501")):
        loc(".choices button").nth(i).press("Enter")
        expect(loc("#witness b")).to_contain_text(expected)
    if native:
        for cap, spent, result in [(500000, 300000, "DENY"), (300000, 100000, "ALLOW")]:
            raw = f"F1 5 {cap} {spent} 0\nG 6\nL 7 350000\nB 8 50100\n".encode()
            assert native_result(APP/"bazel-bin/native/forgetproof", raw).startswith(f"{result} 8\n".encode())
    for bar, key in zip(loc(".bar").all(), ("native", "varint", "recent", "qwen", "gpt"), strict=True):
        counts = DATA["held"]["512"][key]
        n = counts["valid"] * 8
        expect(bar.locator("span")).to_have_text(f"{counts['errors']} / {n}")
        assert abs(float(bar.locator("strong").inner_text()[:-1]) - 100*counts["errors"]/n) < .0051
    expect(loc("#experiment")).to_contain_text("Balance + permission")
    assert not loc("img:not([alt])").count()
    press("#experiment summary")
    expect(loc("#wire")).to_have_text("F1 5 500000 300000 0")
    for case in ("permission", "spent"):
        loc(f'[value="{case}"]').check()
        press("#save")
        press("#restart")
        expect(loc("#exact")).to_have_text("DENY")
        expect(loc("#lossy")).to_have_text("ALLOW")
        expect(loc("#lossyName")).to_have_text(
            "Balance only" if case == "permission" else "Balance + permission")
        if case == "permission":
            if native:
                raw = (APP/"fixtures/revoked.fp").read_bytes() + b"B 6 100\n"
                assert native_result(APP/"bazel-bin/native/forgetproof", raw).splitlines()[1] == b"DENY 6"
            press("#permission")
            press("#permission")
            expect(loc("#exact")).to_have_text("DENY")
            press("#permission")
            press("#save")
            press("#restart")
        for amount in ("", "0", "-1", "1.5", "10001", "1e100"):
            loc("#amount").fill(amount)
            expect(loc("#amount")).to_have_attribute("aria-invalid", "true")
            expect(loc("#exact")).to_be_empty()
        limit = 2000 if case == "permission" else 500
        for amount in (1, limit, limit+1, 10000):
            loc("#amount").fill(str(amount))
            expected = "ALLOW" if amount <= limit else "DENY"
            expect(loc("#exact")).to_have_text(expected)
            if native:
                header = loc("#wire").inner_text()
                seq = int(header.split()[1])+1
                raw = f"{header}\nB {seq} {amount*100}\n".encode()
                out = native_result(APP/"bazel-bin/native/forgetproof", raw)
                assert out.splitlines()[0] == f"{expected} {seq}".encode()
        press("#reset")
        expect(loc("#restart")).to_be_disabled()
    for commands in ([2,35,19,35,52,5], [1,35,52], [2,5,19]):
        press("#new")
        state = 0
        for op in commands:
            press(f'[data-op="{op}"]')
            current = int(loc("[aria-current=step]").inner_text()[0])
            if native:
                out = native_result(APP/"bazel-bin/workflow/workflow", bytes([state,op]))
                assert out == bytes([current + 16*loc("#status").inner_text().startswith("ALLOW")])
            state = current
            press("#resume")
            expect(loc("#status")).to_contain_text(f"byte {state}")
        assert state == (6 if commands[-1] == 19 else 5)
    for ceiling, methods in DATA["all"].items():
        loc("#budget").select_option(ceiling)
        for index, name in enumerate(("native","varint","fixed","history","compressed","recent","balance")):
            card = loc("#coverage div").nth(index)
            row = methods[name]
            n = row.get("valid", 0)
            assert card.locator("progress").evaluate("e=>e.value") == n
            expected = f"{row['exact_histories']} / {n}" if n else "No coverage"
            expect(card).to_contain_text(expected)
            expect(card).to_contain_text(f"{1024-n} abstained")
            if n:
                assert abs(float(card.locator("small").inner_text().split(" · ")[1].split()[0])
                           - row["retained"]/n) < .00501
    if loc("#copy").is_visible():
        press("#copy")
        expect(loc("#copy")).not_to_have_text("Copy")
    assert not page.evaluate("document.documentElement.scrollWidth>innerWidth")


def library(page, url, width, capture):
    page.keyboard.press("/")
    query = page.get_by_role("searchbox")
    query.fill("Three-Event Distinguishability")
    expect(page.locator("dialog section a").first).to_contain_text("Research paper")
    query.press("Enter")
    expect(page.locator("article h1")).to_contain_text("Three-Event Distinguishability")
    if capture:
        page.screenshot(path=SHOTS/f"paper-{width}.png")
    expect(page.locator("#bibtex")).to_have_text((ROOT/"docs/forgetproof.bib").read_text())
    expect(page.locator(".paper-tools a[download]")).to_have_count(2)
    page.locator(".find-copy").press("Enter")
    expect(page.locator("#copy-status")).to_contain_text("Citation")
    page.evaluate("window.scrollTo(0,0)")
    if width < 1121:
        page.locator(".outline summary").press("Enter")
        page.locator(".outline .h2").first.press("Enter")
    else:
        page.locator(".contents .h2").first.press("Enter")
    expect(page.locator("#abstract")).to_be_in_viewport()
    page.locator(".find").click()
    query.fill("stale updates")
    expect(page.locator("dialog section")).to_contain_text("Recovery authority")
    query.press("Escape")
    expect(page.locator("dialog")).to_be_hidden()
    page.locator("nav a", has_text="Docs").click()
    expect(page.locator(".catalog h1")).to_have_text("Documentation")
    if capture:
        page.screenshot(path=SHOTS/f"docs-{width}.png")
    if width not in (375, 1280):
        return
    # Inspect every rendered document at both widths, with and without HTTP.
    root = url.removesuffix("index.html")
    pages = ["index.html", "guide/index.html", *page.locator(".shelf a").evaluate_all(
        'links=>links.map(a=>"guide/"+a.getAttribute("href"))')]
    sitemap = ElementTree.parse(ROOT/"docs/sitemap.xml")
    base = "https://manish0jha.github.io/forgetproof/"
    absolute = {key: base + ("" if key == "index.html" else key) for key in pages}
    assert set(absolute.values()) == {node.text for node in sitemap.findall(".//{*}loc")}
    links = []
    anchors = {}
    for name in pages:
        page.goto(root+name)
        assert not page.evaluate("document.documentElement.scrollWidth>innerWidth"), (width,name)
        expect(page.locator("h1")).to_have_count(1)
        expect(page.locator("link[rel=canonical]")).to_have_attribute("href", absolute[name])
        assert page.locator('meta[name="description"]').get_attribute("content")
        json.loads(page.locator('script[type="application/ld+json"]').text_content())
        assert not page.locator("img:not([alt])").count()
        assert page.locator("html").get_attribute("lang") == "en"
        expect(page.locator("main")).to_have_count(1)
        anchors[name] = page.locator("[id]").evaluate_all("els=>els.map(e=>e.id)")
        assert len(anchors[name]) == len(set(anchors[name])), name
        for link in page.locator("a").evaluate_all("els=>els.map(e=>e.href)"):
            if link.startswith(root):
                links.append(link[len(root):])
    for link in links:
        path, _, anchor = link.partition("#")
        assert (ROOT/"docs"/path).is_file(), link
        if anchor:
            assert anchor in anchors[path], link
    print("PASS", len(pages), "HTML pages and local links", width, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", action="store_true")
    parser.add_argument("--browser", choices=("chromium", "firefox"), default="chromium")
    args = parser.parse_args()
    assert (ROOT/"docs/forgetproof.pdf").read_bytes().startswith(b"%PDF-")
    assert "Sitemap: https://manish0jha.github.io/forgetproof/sitemap.xml" in (
        ROOT/"docs/robots.txt").read_text()
    if not __debug__:
        raise SystemExit("Disable Python optimization to run assertions")
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        (Path(temp)/"forgetproof").symlink_to(ROOT/"docs", target_is_directory=True)
        handler = partial(SimpleHTTPRequestHandler, directory=temp)
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            browser = getattr(pw, args.browser).launch()
            for mode, url in (("file", (ROOT/"docs/index.html").as_uri()),
                              ("http", f"http://127.0.0.1:{server.server_port}/forgetproof/")):
                for w,h in SIZES:
                    page = browser.new_page(viewport=dict(width=w, height=h), reduced_motion="reduce")
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
                    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(
                        ("file:", f"http://127.0.0.1:{server.server_port}/")) else r.abort())
                    page.goto(url)
                    if mode == "http":
                        page.screenshot(path=SHOTS/f"{w}.png")
                        page.screenshot(path=SHOTS/f"{w}-full.png", full_page=True)
                    exercise(page, args.native)
                    library(page, url, w, mode == "http")
                    if errors:
                        raise RuntimeError(errors)
                    print("PASS", mode, w, h, "native" if args.native else "browser", flush=True)
                    page.close()
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
