"""Local completions only. A journal row is immutable once recorded."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from .challenge import HELD, history, wire
from .local_model import DIGEST, load, generate

APP = Path(__file__).resolve().parents[1]
HASHES = {"qwen": DIGEST, "gpt": "8ecb5d4ad6172c63f9cbf1a07a04e525985a8a11a6e516da02b674c4010de716"}
SYSTEM, = [s[2:] for s in Path(__file__).with_name("VALIDATION.md").read_text().splitlines()
           if s.startswith("> ")]


def fingerprint(name, seed):
    return hashlib.sha256(HASHES[name].encode()+SYSTEM.encode()+wire(history(seed))).hexdigest()


def journal(name):
    return APP/".build"/f"validation-{name}.jsonl"


def read(name):
    rows = {}
    if journal(name).exists():
        for line in journal(name).read_text().splitlines():
            row = json.loads(line)
            seed = row["seed"]
            if seed in rows or seed not in HELD or row["key"] != fingerprint(name, seed):
                raise ValueError("unexpected or duplicate completion")
            rows[seed] = row
    return rows


def gpt():
    from llama_cpp import Llama
    path = Path(os.environ["FP_GPT"])
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != HASHES["gpt"]:
            raise RuntimeError("unexpected GPT model")
    return Llama(model_path=str(path), n_ctx=4096, n_threads=8, n_threads_batch=10,
                 n_gpu_layers=0, seed=1701, verbose=False)


def run(name):
    if subprocess.check_output(["hostname.exe"], text=True).strip().lower() != os.environ.get("FORGETPROOF_HOST", "").strip().casefold():
        raise RuntimeError("wrong host")
    os.umask(0o077)
    rows = read(name)
    if len(rows) == len(HELD):
        print(name, "journal complete")
        return
    model = load() if name == "qwen" else gpt()
    with journal(name).open("a") as out:
        for seed in HELD:
            if seed in rows:
                continue
            message = wire(history(seed)).decode()
            if name == "qwen":
                text, usage = generate(model, SYSTEM, message, 32)
            else:
                prompt = ("<|start|>system<|message|>You are ChatGPT.\nReasoning: low<|end|>"
                          "<|start|>developer<|message|>"+SYSTEM+"<|end|>"
                          "<|start|>user<|message|>"+message+"<|end|>"
                          "<|start|>assistant<|channel|>final<|message|>")
                r = model.create_completion(prompt, temperature=0, seed=1701, max_tokens=32,
                                            stop=["<|return|>", "<|end|>"])
                text, usage = r["choices"][0]["text"], r["usage"]
            out.write(json.dumps(dict(seed=seed, key=fingerprint(name, seed), text=text,
                                      tokens=usage["completion_tokens"]))+"\n")
            out.flush()
            os.fsync(out.fileno())
            print(name, seed, usage["completion_tokens"], flush=True)


if __name__ == "__main__":
    run(sys.argv[1])
