# Preview and publish the site

The frontend is plain HTML, CSS, SVG and JavaScript. All assets are local. The interactive purchase example uses a small deterministic browser model. The research links point to this repository.

## Local preview

Open `docs/index.html` directly or use this command from the repository root.

```bash
python3 -m http.server 8080 --bind 127.0.0.1 --directory docs
```

Open http://127.0.0.1:8080/ and stop with Ctrl+C. Check the page at 375 px and 1280 px, try the examples with the keyboard and inspect the study links. The native Rattle viewer has its own [walkthrough](applications/forgetproof/DEMO.md).

## GitHub Pages

The owner controls publication. A private repository may still expose a published Pages site to the internet. Keep Pages disabled until publication is intentional.

1. Review the release scope, repository history, research qualifications, licensing and [build instructions](BUILD.md). Confirm the Python walkthrough on a fresh clone.
2. When ready for public release, the repository owner can change repository visibility and open **Settings → Pages**.
3. Under **Build and deployment**, choose **Deploy from a branch**, select **main** and **/docs**, then **Save**.
4. Wait for the GitHub deployment and follow the published link. The expected address is https://manish0jha.github.io/forgetproof/ if the owner and repository name stay unchanged. Check the mobile layout, experiment and external links at that address.

No custom workflow or external build service is required. Relative asset URLs support a project subdirectory. The `.nojekyll` file keeps the static assets intact. Use the repository's Pages settings to unpublish if needed.

## Browser regression

With Python Playwright 1.56 and its Chromium headless shell installed, run `python3 tools/site_check.py`. The test serves only the site on loopback under /forgetproof/ and also opens the file directly. Screenshots stay in the ignored application build tree. For the optional WSL environment, set the approved host locally as in [BUILD.md](BUILD.md#full-study) and run the following from the root.

```bash
a=applications/forgetproof
"$a/desktop/sdk-env.sh"
"$a/desktop/browser-env.sh"
b="$PWD/$a/.build/browser"
LD_LIBRARY_PATH="$b/runtime/usr/lib/x86_64-linux-gnu" PLAYWRIGHT_BROWSERS_PATH="$b/binaries" \
  "$b/bin/python" -B tools/site_check.py
```

Append `--native` after building both proof-enabled programs to compare purchase boundaries and workflow transitions against verdict-matched executables. Review keyboard focus, reduced motion, viewport screenshots and the [social preview](docs/preview.png) manually. The owner can upload that PNG under repository social preview settings when publishing. Published Open Graph URLs assume the project address above.

## Research library

Open [the full paper](docs/guide/paper.html) or [the HTML documentation](docs/guide/index.html) directly. Press / to search the library, Enter to follow the first match and Escape to close. The site loads its local search index on demand. Search terms stay in the browser. Use the browser print menu to save a PDF.

The Markdown files are the source of the reading pages. After editing them, regenerate the checked-in HTML, local index and sitemap from the repository root. The generator uses Python 3.11+ and markdown-it-py 3.0.0. Visitors and the public validation command need no Python packages for the site.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install markdown-it-py==3.0.0
.venv/bin/python tools/build_guide.py
.venv/bin/python tools/build_guide.py --check
```

Review the generated diff, then run the browser regression. Add new guides to the chapter list in the generator. Keep private notes outside the published source folders. The canonical URLs, structured data, social preview and [sitemap](docs/sitemap.xml) target the future GitHub Pages project path. Update them if hosting changes. Local preview does not submit URLs for indexing.

## Reader downloads and publication checks

The paper page offers the [paper PDF](docs/forgetproof.pdf), [BibTeX](docs/forgetproof.bib) and [reproduction guide](docs/reproduce.txt). The [LaTeX manuscript](paper/main.tex) is the typeset edition. Its numbered bibliography is embedded. Keep the [Markdown reading edition](applications/forgetproof/research/PAPER.md) in sync with the argument, citations and tables. Regenerate the HTML as above.

With pdfLaTeX on PATH (tested with TeX Live 2023, Latin Modern and the recommended LaTeX packages), run the first command below. It compiles the source in a temporary directory with shell escape disabled and writes the PDF and a source-only archive at .build/forgetproof-arxiv.zip. The single file main.tex also compiles directly with repeated pdfLaTeX passes. Inspect the result and check the browser editions before committing. Building does not submit the paper.

```bash
python3 tools/print_paper.py
# Optional publication audit with PyMuPDF installed
python3 tools/check_paper.py
export LD_LIBRARY_PATH="$b/runtime/usr/lib/x86_64-linux-gnu"
export PLAYWRIGHT_BROWSERS_PATH="$b/binaries"
"$b/bin/python" tools/site_check.py --native
"$b/bin/python" -m playwright install firefox
"$b/bin/python" tools/site_check.py --browser firefox
```

The [robots file](docs/robots.txt) is a template for the host root. A GitHub project subdirectory cannot set crawler policy for the entire host. The sitemap URL is also available in the homepage metadata. No crawler setting protects private content.

After publication approval, confirm the live site before setting the repository homepage. Use the existing social preview image. Verify that only the owner has write access, pull requests are limited to collaborators, and Issues, Discussions, Projects and the Wiki are off. Check branch rules and the links on the public site. The offline validator is suitable for a future automated check. Running it locally requires no hosted runners.
