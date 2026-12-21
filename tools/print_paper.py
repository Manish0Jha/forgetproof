"""Typeset the generated paper locally with Playwright Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1]/"docs"
BASE = "https://manish0jha.github.io/forgetproof/guide/"
STYLE = """
@page { size: A4; margin: 21mm 22mm 23mm }
body { color:#182f30; font:11.5pt/1.48 'Liberation Serif',serif; margin:0 }
h1,h2,h3,.byline { font-family:'Liberation Sans',sans-serif; text-wrap:balance }
h1 { font-size:26pt; letter-spacing:-.7pt; line-height:1.1; margin:0 0 12pt }
h2,h3 { break-after:avoid; margin:17pt 0 6pt; color:#075e55; line-height:1.18 }
h2 { font-size:16pt } h3 { font-size:13pt }
.byline { font-size:10pt; font-weight:bold; border-top:2pt solid #075e55; padding-top:9pt }
p,li { orphans:3; widows:3; margin:0 0 8pt }
ul { padding-left:16pt }
a { color:#075e55; text-decoration:underline; text-underline-offset:2px }
code { font:9pt monospace; overflow-wrap:anywhere }
pre { white-space:pre-wrap; break-inside:avoid; background:#edf5f3; padding:10pt }
table { border-collapse:collapse; font-size:9pt; break-inside:avoid }
td,th { padding:4pt; border-bottom:1px solid #bbc9c6 }
"""

def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.route("**/*", lambda route: route.abort())
        page.set_content((DOCS/"guide/paper.html").read_text(encoding="utf-8")
                         .replace('<script defer src="../reader.js"></script>', ''))
        page.evaluate("""base => {
          const article = document.querySelector('article');
          const citation = article.querySelector('#cite');
          while (citation.nextSibling) citation.nextSibling.remove();
          citation.remove();
          article.querySelector('.paper-tools').remove();
          const title = article.querySelector('h1');
          document.title = title.textContent;
          title.insertAdjacentHTML('afterend',
            '<p class="byline">Manish_o · ForgetProof v0.2.0 · Open Research Release</p>');
          for (const a of article.querySelectorAll('a[href]'))
            a.href = new URL(a.getAttribute('href'), base + 'paper.html');
          document.body.replaceChildren(article);
        }""", BASE)
        page.add_style_tag(content=STYLE)
        raw = page.pdf(prefer_css_page_size=True, print_background=True, tagged=True,
                       display_header_footer=True, header_template="<span></span>",
                       footer_template="""<div style="font:9px sans-serif;width:100%;margin:0 22mm;
                       color:#426563">FORGETPROOF &nbsp; / &nbsp; WORKING DRAFT
                       <span style="float:right"><span class="pageNumber"></span>
                       &nbsp; / &nbsp; <span class="totalPages"></span></span></div>""")
        browser.close()
    if any(token in raw for token in (b"file:/", b"/home/", b"127.0.0.1")):
        raise ValueError("Local reference in paper")
    (DOCS/"forgetproof.pdf").write_bytes(raw)


if __name__ == "__main__":
    main()
