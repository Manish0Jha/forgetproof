"""Render trusted project Markdown as a self-contained static reading site."""
from html import escape, unescape
from pathlib import Path
import argparse
import json
import re
from urllib.parse import urlsplit

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
APP = ROOT / "applications/forgetproof"
BASE = "https://manish0jha.github.io/forgetproof/"
REPO = "https://github.com/Manish0Jha/forgetproof"
MD = MarkdownIt("commonmark", {"html": False}).enable("table")
# The order doubles as a reading path. Each summary also serves as page metadata.
CHAPTERS = {
    "Getting started": [
        ("overview", "README", "Project overview", "See how a revoked purchase survives a restart and run the Python demonstration."),
        ("build", "BUILD", "Installation & verification", "Install the pinned Rattle toolchain, build both native modes and compare executable bytes with the verified verdict."),
        ("demo", "app/DEMO", "Native replay lab", "Compare a synthetic event history with a saved checkpoint in the local native viewer."),
        ("application", "app/README", "Application guide", "Find the policy models, native targets and host responsibilities for each experiment."),
        ("implementation", "app/IMPLEMENTATION", "Source map", "Trace an event from the host through the parser, checkpoint and independent replay oracle."),
        ("windows", "app/desktop/README", "Windows & WSL2", "Set up the Linux build on Windows and interpret each wrapper command."),
        ("agents", "AGENTS", "Coding agents", "Give a coding assistant reproducible tasks for development, browser tests and verification."),
    ],
    "Research & evidence": [
        ("paper", "app/research/PAPER", "Research paper", "Which facts must an AI purchasing agent remember? Read the complete study of revocation, bounded decision equivalence and 8,192 synthetic purchase decisions."),
        ("lab", "app/research/LAB", "Researcher’s guide", "Challenge the assumptions and design an independent test of policy memory."),
        ("minimality", "app/research/MINIMALITY", "Minimum decision memory", "Follow the checked horizon criterion and the separate counting argument behind the 129-bit bound."),
        ("proof-map", "app/PROOF_MAP", "Proof map", "Inspect the entry guarantees, byte-stream contracts, replay theorems and trusted assumptions."),
        ("validation", "app/research/VALIDATION", "Study design", "Review sampling, controls, storage accounting and local model configurations for the paired experiment."),
        ("final-results", "app/research/FINAL_RESULTS", "Closing study results", "Compare coverage, false approvals, false denials, invalid answers and intervals at six memory ceilings."),
        ("benchmarks", "app/BENCHMARKS", "Benchmark methods", "Reproduce the native workloads, differential session comparisons and streaming benchmark."),
        ("study", "app/research/STUDY", "Earlier study design", "Inspect the original local summary prompts, sampling and scoring protocol."),
        ("study-results", "app/research/STUDY_RESULTS", "Earlier model results", "Examine the earlier 16-history local model experiment and its invalid decision vectors."),
        ("review", "app/research/REVIEW", "Counterexamples", "Explore failed generalizations, including forged checkpoints and queries about past consent."),
        ("questions", "app/OPEN_QUESTIONS", "Open questions", "Find research directions in recovery, policy evolution and independent reproduction."),
    ],
    "Policy & integration": [
        ("enterprise", "app/research/ENTERPRISE", "Enterprise evaluation", "Plan a synthetic enterprise evaluation for delegation, revocation, stale retries and shared budgets."),
        ("protocol", "app/PROTOCOL", "Wire formats", "Read the input and output rules for F1 purchases, W1 witnesses, D1 disclosure and G2 budgets."),
        ("workflow", "app/workflow/README", "Ordered approvals", "Inspect the seven workflow states and the roles required for approval, cancellation and execution."),
        ("agent-demo", "app/AGENT_DEMO", "MCP tool integration", "Follow a scoped request through host checks, withdrawal and authority recovery."),
        ("authority", "app/AUTHORITY", "Recovery authority", "Test stale updates, concurrent requests and historical receipts across restarts."),
        ("operations", "app/OPERATIONS", "Operations & threats", "Run the optional study and review retention, recovery and failure assumptions."),
        ("decisions", "app/DECISIONS", "Design decisions", "Understand the design choices behind checkpoint formats, synthetic evaluation and trusted storage."),
    ],
    "Reproduction & project": [
        ("progress", "app/PROGRESS", "Validation record", "Look up original compiler, executable and theorem identities and the recorded evidence."),
        ("reproduction", "app/REPRODUCTION", "Isolated reproduction", "Repeat the study in a separate checkout with isolated dependencies on the same host."),
        ("results", "app/RESULTS", "Historical results", "Trace earlier milestones and distinguish their measurements from current contracts."),
        ("release", "RELEASE_READINESS", "Release checklist", "Review the release gates, tested platforms, open limitations and source package procedure."),
        ("dependencies", "DEPENDENCIES", "Dependencies & notices", "Identify the runtime and build dependencies and the source distribution boundary."),
        ("contributing", "CONTRIBUTING", "Independent work", "Use your own copy to reproduce results and test changes."),
        ("security", "SECURITY", "Security guidance", "Learn how to handle a suspected vulnerability without disclosing sensitive details publicly."),
        ("conduct", "CODE_OF_CONDUCT", "Code of conduct", "Read the participation and moderation expectations for the project."),
        ("changes", "CHANGELOG", "Change history", "Review the scope of the v0.2.0 Open Research Release."),
        ("pages", "PAGES", "Website guide", "Preview the website, regenerate the documentation and test the browser simulations."),
    ],
}
PAGES = {slug: (group, ROOT / (src.replace("app/", "applications/forgetproof/") + ".md"), title, desc)
         for group, rows in CHAPTERS.items() for slug, src, title, desc in rows}
LINKS = {path: slug + ".html" for slug, (_, path, _, _) in PAGES.items()}


def rewrite(path, url):
    parsed = urlsplit(url)
    if parsed.scheme or not parsed.path:
        return url
    target = (path.parent / parsed.path).resolve()
    if not target.exists():
        raise ValueError(f"Missing link in {path.name} to {url}")
    if target in LINKS:
        dest = LINKS[target]
    elif target.is_relative_to(DOCS):
        dest = "../" + ("index.html" if target == DOCS else target.relative_to(DOCS).as_posix())
    else:
        kind = "tree" if target.is_dir() else "blob"
        dest = f"{REPO}/{kind}/main/{target.relative_to(ROOT).as_posix()}"
    return dest + ("#" + parsed.fragment if parsed.fragment else "")


def render(path):
    tokens = MD.parse(path.read_text(encoding="utf-8"))
    toc = []
    for i, token in enumerate(tokens):
        if token.type == "heading_open" and token.tag != "h1":
            label = tokens[i+1].content
            anchor = re.sub(r"[^\w -]", "", label.lower()).replace(" ", "-")
            token.attrSet("id", anchor)
            toc.append(f'<a class="{token.tag}" href="#{anchor}">{escape(label)}</a>')
        for child in token.children or []:
            for attr in ("href", "src"):
                if child.attrGet(attr):
                    child.attrSet(attr, rewrite(path, child.attrGet(attr)))
    body = MD.renderer.render(tokens, MD.options, {})
    body = body.replace("<table>", '<div class="scroll-table" role="region" aria-label="Scrollable table" tabindex="0"><table>')
    return body.replace("</table>", "</table></div>"), "".join(toc)


def sidebar(current):
    parts = []
    for group, rows in CHAPTERS.items():
        parts.append(f'<h2>{escape(group)}</h2>')
        for slug, _, title, _ in rows:
            mark = ' aria-current="page"' if slug == current else ""
            parts.append(f'<a href="{slug}.html"{mark}>{escape(title)}</a>')
    return "\n".join(parts)


def template(slug, title, desc, content):
    url = BASE + "guide/" + slug + ".html"
    schema = {"@context": "https://schema.org", "@type": "TechArticle", "headline": title,
              "url": url, "description": desc, "inLanguage": "en", "isPartOf": BASE}
    citation = ""
    if slug == "paper":
        citation = """<meta name="citation_title" content="ForgetProof: Exact Memory Bounds and Three-Event Distinguishability for Revocable Spending Policies">
<meta name="citation_pdf_url" content="https://manish0jha.github.io/forgetproof/forgetproof.pdf">
<meta name="citation_publication_date" content="2026/12">
<meta name="citation_author" content="Manish Ojha">
<meta name="citation_abstract_html_url" content="https://manish0jha.github.io/forgetproof/guide/paper.html#abstract">"""
        schema.update({"@type": "ScholarlyArticle", "headline": "ForgetProof: Exact Memory Bounds and Three-Event Distinguishability for Revocable Spending Policies",
                       "author": {"@type": "Person", "name": "Manish Ojha", "url": "https://github.com/Manish0Jha"}})
    if slug == "index":
        schema["@type"] = "CollectionPage"
    return f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · ForgetProof</title>
<meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{escape(title)} · ForgetProof">
<meta property="og:type" content="article">
<meta property="og:description" content="{escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}preview.png">
<meta name="twitter:card" content="summary_large_image">{citation}
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
<link rel="icon" href="../mark.svg">
<link rel="stylesheet" href="../style.css">
<link rel="stylesheet" href="../reader.css">
<script defer src="../reader.js"></script>
</head><body class="reading">
<a href="#main" class="skip">Skip to content</a>
<header><div class="nav wrap">
<a class="brand" href="../index.html"><img src="../mark.svg" alt="" width="32" height="32">ForgetProof</a>
<nav aria-label="Main"><a href="../index.html#experiment">Experiment</a><a href="paper.html">Paper</a><a href="index.html">Docs</a>
<button type="button" class="find" hidden>Search <kbd>/</kbd></button></nav></div></header>
{content}
<footer><div class="wrap"><a href="../index.html">ForgetProof home</a><a href="index.html">Documentation</a><a href="{REPO}">GitHub ↗</a></div></footer>
</body></html>
'''


def build():
    found = set(ROOT.glob("*.md")) | set(APP.glob("*.md"))
    for directory in ("workflow", "desktop", "research"):
        found.update((APP/directory).glob("*.md"))
    if found != LINKS.keys():
        raise ValueError(f"Review documentation inventory {found ^ LINKS.keys()}")
    search, cards, outputs = [], [], {}
    for group, rows in CHAPTERS.items():
        cards.append(f'<section><h2>{escape(group)}</h2><div class="shelf">')
        for slug, _, title, desc in rows:
            path = PAGES[slug][1]
            body, toc = render(path)
            text = " ".join(unescape(re.sub("<[^>]+>", " ", body)).split())
            search.append([slug, title, desc, text])
            cards.append(f'<a href="{slug}.html"><b>{escape(title)} →</b><small>{escape(desc)}</small></a>')
            if slug == "paper":
                helper = f"""<div class="paper-tools">
<a href="{REPO}/blob/main/paper/main.tex">LaTeX source ↗</a>
<details><summary>New to formal verification? Start here</summary>
<p>Imagine two accounts that both show $2,000 left. One owner has withdrawn permission. A $1 request tells the accounts apart. The paper asks which other differences can become visible after future edits.</p>
<p><b>Observer</b> means what we compare, here the future approval and denial sequence. <b>Cursor</b> means the last event number. <b>Horizon</b> means how many more events fit before that number runs out. A <b>witness</b> is a sequence that produces different answers.</p>
<p>For the experiments, jump to the closing study. For the mathematical argument, start with the model. The executable has its own contract and trusted assumptions.</p>
</details>
<a href="../forgetproof.pdf" download>Download PDF</a><a href="#cite">BibTeX</a><a href="../reproduce.txt" download>Reproduction guide</a><br>
<a href="#model-and-claim">Model</a><a href="#closing-study">Closing study</a><a href="proof-map.html">Proof scope</a><a href="{REPO}/blob/main/CITATION.cff">Cite software ↗</a>
</div>"""
                # Give each bibliography entry a stable target in the reading edition.
                before, marker, refs = body.partition('<h2 id="references">')
                if not marker:
                    raise ValueError("Paper bibliography missing")
                numbers = iter(range(1, refs.count("<li>") + 1))
                refs = re.sub("<li>", lambda _: f'<li id="ref-{next(numbers)}">', refs)
                before = re.sub(r"\[(\d+)\]", r'<a href="#ref-\1">[\1]</a>', before)
                body = before.replace("</p>", "</p>" + helper, 1) + marker + refs
                bib = escape((DOCS/"forgetproof.bib").read_text(encoding="utf-8"))
                body += f"""<h2 id="cite">Cite the paper</h2>
<pre><code id="bibtex">{bib}</code></pre>
<button class="find-copy" type="button" hidden>Copy BibTeX</button>
<span id="copy-status" role="status"></span>
<a href="../forgetproof.bib" download>Download .bib</a>"""
                toc += '<a class="h2" href="#cite">Cite the paper</a>'
            source = f"{REPO}/blob/main/{path.relative_to(ROOT).as_posix()}"
            jump = f'<details class="outline"><summary>On this page</summary>{toc}</details>' if toc else ""
            next_slug = list(PAGES)[len(search) % len(PAGES)]
            content = f'''<div class="layout">
<aside class="library"><a href="index.html">All documentation</a>{sidebar(slug)}</aside>
<main id="main">
<div class="crumb"><a href="index.html">Docs</a> / {escape(group)} · {max(1,round(len(text.split())/220))} min read</div>
{jump}
<article>{body}</article>
<div class="endlinks"><a href="{source}">Markdown on GitHub ↗</a><a href="{next_slug}.html">Next · {escape(PAGES[next_slug][2])} →</a></div>
</main>
<aside class="contents">{"<b>On this page</b>" if toc else ""}{toc}<button class="print" hidden>Print / Save PDF</button><a href="#main">Back to top ↑</a></aside>
</div>'''
            seo_title = "Exact Memory Bounds and Three-Event Distinguishability for Revocable Spending Policies" if slug == "paper" else title
            outputs[slug + ".html"] = template(slug, seo_title, desc, content)
        cards.append("</div></section>")
    intro = "Read the research paper, run the walkthrough or trace a native decision from input bytes to a verified contract."
    content = f'''<main class="wrap catalog" id="main">
<span class="label">Open Research Release / v0.2.0</span><h1>Documentation</h1><p class="intro">{intro}</p>
<div class="actions"><a class="button" href="build.html">Start the walkthrough →</a>
<a class="link" href="paper.html">Read the paper</a><a class="link" href="enterprise.html">Evaluate a use case</a></div>
{"".join(cards)}</main>'''
    outputs["index.html"] = template("index", "Documentation & research library", intro, content)
    outputs["search.js"] = "window.fpIndex = " + json.dumps(search, ensure_ascii=False, indent=1) + ";\n"
    urls = [BASE] + [BASE+"guide/"+key+".html" for key in ("index", *PAGES)]
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sitemap += "".join(f"<url><loc>{url}</loc></url>\n" for url in urls)
    return {DOCS/"sitemap.xml": sitemap + "</urlset>\n", **{DOCS/"guide"/k: v for k,v in outputs.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = build()
    stale = set((DOCS/"guide").glob("*.html")) - files.keys()
    for path, data in files.items():
        if args.check:
            if not path.exists() or path.read_bytes() != data.encode():
                stale.add(path)
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data.encode())
    if stale:
        raise SystemExit(f"Stale guide files {stale}")
    print(len(PAGES), "documents, catalog, local search and sitemap")
