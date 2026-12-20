"""Headless browser checks on loopback. Screenshots stay under .build."""

import hashlib
from threading import Thread
from playwright.sync_api import sync_playwright, expect

from .server import create, BINARY


def main():
    with create() as server, sync_playwright() as pw:
        thread = Thread(target=server.serve_forever,daemon=True)
        thread.start()
        browser = pw.chromium.launch()
        try:
            for width in (1280, 375):
                page = browser.new_page(viewport={"width":width,"height":920})
                page.goto(f"http://127.0.0.1:{server.server_port}")
                answers = page.locator("#answers")
                expect(answers).to_contain_text("DENY 6")
                expect(answers).to_contain_text("ALLOW 6")
                expect(page.locator("#hash")).to_have_text(hashlib.sha256(BINARY.read_bytes()).hexdigest())
                if page.evaluate("document.documentElement.scrollWidth > innerWidth"):
                    raise RuntimeError("horizontal overflow")
                page.screenshot(path=BINARY.parent/f"demo-{width}.png", full_page=True)
                page.locator("#restart").press("Enter")
                expect(page.locator("#history")).to_be_hidden()
                expect(page.locator("#compare")).to_contain_text("off")
                page.locator("#future").fill("B 0")
                page.locator("#run").press("Enter")
                expect(page.locator("#error")).to_contain_text("Invalid")
                page.locator("[data-case=headroom]").click()
                expect(answers).to_contain_text("ALLOW 8")
                expect(answers).to_contain_text("DENY 8")
                page.locator("[data-case=consent]").click()
                expect(answers).to_contain_text("DENY 6")
                page.locator("#future").fill("C 1\nX 60")
                page.locator("#run").click()
                expect(answers).to_contain_text("ALLOW 7")
                with page.expect_download() as request:
                    page.locator("#download").click()
                if request.value.failure():
                    raise RuntimeError("download failed")
                server.binary = BINARY.with_name("absent")
                page.locator("#run").click()
                expect(page.locator("#error")).to_contain_text("missing")
                server.binary = BINARY
                page.locator("#run").click()
                expect(answers).to_contain_text("ALLOW 7")
                page.locator("[data-case=group]").click()
                expect(answers).to_contain_text("DENY 7")
                expect(answers).to_contain_text("ALLOW 8")
                expect(answers).to_contain_text("DENY 8")
                page.locator("#restart").click()
                expect(page.locator("#history")).to_be_hidden()
                page.close()
                print("PASS", width)
        finally:
            browser.close()
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
