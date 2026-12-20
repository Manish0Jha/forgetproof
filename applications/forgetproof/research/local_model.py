"""In-process CPU-only inference from already installed weights."""

import hashlib
import os
from pathlib import Path
import subprocess

MODEL = "Qwen2.5-7B-Instruct"
DIGEST = "2bada8a7450677000f678be90653b85d364de7db25eb5ea54136ada5f3933730"


def load():
    from llama_cpp import Llama
    host = subprocess.check_output(["hostname.exe"], text=True).strip().casefold()
    if host != os.environ.get("FORGETPROOF_HOST", "").strip().casefold():
        raise RuntimeError("unexpected Windows host")
    path = Path(os.environ["FP_GGUF"])
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != DIGEST:
            raise RuntimeError("wrong local model revision")
    return Llama(model_path=str(path), chat_format="chatml", n_ctx=4096,
                 n_threads=8, n_threads_batch=10, n_gpu_layers=0, seed=1701,
                 verbose=False)


def generate(model, system, message, budget):
    response = model.create_chat_completion(
        messages=[{"role": "system", "content": system}, {"role": "user", "content": message}],
        max_tokens=budget, temperature=0, seed=1701,
    )
    return response["choices"][0]["message"]["content"], response["usage"]
