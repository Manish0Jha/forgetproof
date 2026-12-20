"""Chromium smoke and parity tests for the offline and project Pages layouts."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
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
        elif "/blob/main/" in href:
            assert (ROOT/href.split("/blob/main/")[1]).is_file(), href
        else:
            assert href == "https://github.com/Manish0Jha/forgetproof"
    assert page.evaluate("[...document.images].every(i=>i.naturalWidth>0)")
    assert not page.evaluate("document.documentElement.scrollWidth>innerWidth")
    brand = loc("header .brand").bounding_box()
    assert brand["x"] + brand["width"] + 10 <= loc("nav").bounding_box()["x"]
    for bar, key in zip(loc(".bar").all(), ("native", "varint", "recent", "qwen", "gpt"), strict=True):
        counts = DATA["held"]["512"][key]
        n = counts["valid"] * 8
        expect(bar.locator("span")).to_have_text(f"{counts['errors']} / {n}")
        assert abs(float(bar.locator("strong").inner_text()[:-1]) - 100*counts["errors"]/n) < .0051
    press("summary")
    expect(loc("#wire")).to_have_text("F1 5 500000 300000 0")
    for case in ("permission", "spent"):
        loc(f'[value="{case}"]').check()
        press("#save")
        press("#restart")
        expect(loc("#exact")).to_have_text("DENY")
        expect(loc("#lossy")).to_have_text("ALLOW")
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Disable Python optimization to run assertions")
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        (Path(temp)/"forgetproof").symlink_to(ROOT/"docs", target_is_directory=True)
        handler = partial(SimpleHTTPRequestHandler, directory=temp)
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            browser = pw.chromium.launch()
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
                    if errors:
                        raise RuntimeError(errors)
                    print("PASS", mode, w, h, "native" if args.native else "browser", flush=True)
                    page.close()
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
