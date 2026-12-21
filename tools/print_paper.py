"""Build the working paper from a clean, self-contained arXiv source archive."""
from pathlib import Path
import hashlib
import re
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    output = ROOT / ".build"
    output.mkdir(exist_ok=True)
    source = (ROOT / "paper/main.tex").read_bytes()
    with tempfile.TemporaryDirectory(dir=output) as folder:
        tmp = Path(folder)
        archive = tmp / "forgetproof-arxiv.zip"
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr(zipfile.ZipInfo("main.tex"), source, compress_type=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(archive) as z:
            z.extractall(tmp)
        # Keep the archive's compilation independent of the checkout.
        for _ in range(3):
            result = subprocess.run(
                ["pdflatex", "-no-shell-escape", "-interaction=nonstopmode",
                 "-halt-on-error", "main.tex"], cwd=tmp,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if result.returncode:
                raise SystemExit(result.stdout[-2000:])
        warnings = [line for line in result.stdout.splitlines() if re.search(
            r"Warning:|Overfull|Missing character:|undefined references", line)]
        if warnings:
            raise SystemExit("\n".join(warnings))
        pdf = tmp / "main.pdf"
        for path in (pdf, archive):
            print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name)
        pdf.replace(ROOT / "docs/forgetproof.pdf")
        archive.replace(output / archive.name)


if __name__ == "__main__":
    main()
