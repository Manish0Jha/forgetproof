"""Publication audit. Requires PyMuPDF and the output of print_paper.py."""
from pathlib import Path
import re
import zipfile

import pymupdf

ROOT = Path(__file__).resolve().parents[1]


def check_commands(name, text):
    text = " ".join(text.split())
    for command in ("python3 quickstart.py", "python3 tools/validate.py --public"):
        if command not in text:
            raise ValueError(f"{name} lacks the copyable command {command!r}")


def main():
    tex = (ROOT / "paper/main.tex").read_text()
    md = (ROOT / "applications/forgetproof/research/PAPER.md").read_text()
    html = (ROOT / "docs/guide/paper.html").read_text()
    with zipfile.ZipFile(ROOT / ".build/forgetproof-arxiv.zip") as archive:
        if archive.namelist() != ["main.tex"] or archive.read("main.tex") != tex.encode():
            raise ValueError("Source archive differs from manuscript")
    with pymupdf.open(ROOT / "docs/forgetproof.pdf") as pdf:
        text = " ".join(page.get_text() for page in pdf)
        title = md.splitlines()[0].removeprefix("# ")
        if pdf.metadata["title"] != title or title not in html or "??" in text:
            raise ValueError("Title mismatch or unresolved PDF reference")
        for name, body in (("Markdown", md), ("HTML", html), ("PDF", text)):
            check_commands(name, body)
        refs = re.findall(r"\\href\{([^}]+)\}", tex)
        urls = {link["uri"] for page in pdf for link in page.get_links() if "uri" in link}
        if not refs or set(refs) != urls or any(u not in md or u not in html for u in refs):
            raise ValueError("Bibliography links differ across editions")
        print(f"PASS {len(pdf)} pages, {len(refs)} links, source archive and reproduction commands")


if __name__ == "__main__":
    main()
