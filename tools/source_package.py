"""Assemble only committed source, then verify and run it in a temporary directory."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def main():
    os.umask(0o077)
    if git("status", "--porcelain"):
        raise SystemExit("Review pending changes before packaging")
    rev = git("rev-parse", "HEAD").decode().strip()
    output = ROOT/".build"
    output.mkdir(exist_ok=True)
    path = output/f"forgetproof-0.2.0-{rev[:12]}.zip"
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        archive = Path(tmp)/"source.zip"
        clean = Path(tmp)/"checkout"
        manifest = {}
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as out:
            def add(name, raw, mode=0o100644):
                info = zipfile.ZipInfo(name)
                info.create_system = 3
                info.external_attr = mode << 16
                out.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED)
                manifest[name] = hashlib.sha256(raw).hexdigest()

            for entry in git("ls-tree", "-rz", rev).split(b"\0")[:-1]:
                desc, raw_name = entry.split(b"\t", 1)
                mode, kind, oid = desc.decode().split()
                name = raw_name.decode()
                if kind != "blob" or mode not in ("100644", "100755") or any(
                        part.startswith((".build", ".env", ".rattle-upstream", "bazel-"))
                        for part in Path(name).parts) or name.endswith(
                        (".zip", ".gguf", ".jsonl", ".db", ".sqlite", ".log", ".key", ".pem")):
                    raise ValueError(f"Unexpected source entry {name}")
                add(name, git("cat-file", "blob", oid), int(mode, 8))
            add("REVISION", (rev+"\n").encode())
            add("SHA256SUMS", "".join(f"{sha}  {name}\n" for name, sha in sorted(manifest.items())).encode())
        with zipfile.ZipFile(archive) as check:
            if sorted(check.namelist()) != sorted(manifest):
                raise ValueError("Archive inventory differs")
            check.extractall(clean)
        for name, sha in manifest.items():
            if hashlib.sha256((clean/name).read_bytes()).hexdigest() != sha:
                raise ValueError(f"Manifest mismatch for {name}")
        subprocess.run([sys.executable, "-B", "tools/validate.py", "--public"],
                       cwd=clean, check=True, env={"PATH":"/usr/bin:/bin"})
        if path.exists() and path.read_bytes() != archive.read_bytes():
            raise ValueError("Conflicting archive at same revision")
        archive.replace(path)
    print(hashlib.sha256(path.read_bytes()).hexdigest(), path)


if __name__ == "__main__":
    main()
