# Operation and reproduction

Start at the repository root in Ubuntu WSL2 after completing the [build guide](desktop/README.md) and setting `FORGETPROOF_HOST`. Keep a clean checkout for packaging. Run the README installation first. Use the pinned SDK environment and a separate local browser environment with Python 3.12, Playwright 1.56.0 and Chromium. Install the Linux Chromium runtime dependencies if missing. A local extraction under browser/runtime/usr/lib/x86_64-linux-gnu is supported. Do not expose local services to the network.

```bash
a=applications/forgetproof
"$a/desktop/sdk-env.sh"
b="$a/.build/browser"
"$a/desktop/browser-env.sh"
# Local inference only, with the previously installed GGUF
python3 -m venv "$a/.build/inference"
"$a/.build/inference/bin/python" -m pip install --no-binary llama-cpp-python llama-cpp-python==0.3.18
# Set FP_GGUF to the installed Qwen file per AGENT_DEMO.md.
# Set FP_GPT to the installed GPT-OSS GGUF. Check hashes in research/generations.py and local_model.py.
python3 -B "$a/desktop/suite.py" --live
# Repeat with the same journal and recorded agent calls, without new inference.
python3 -B "$a/desktop/suite.py"
```

The suite prints the private output directory, runs builds sequentially and stops at the first failure. Exit 0 covers the selected execution checks only, 1 indicates failure, 2 incomplete prerequisites and 3 timeout. Inspect report.json and each named stdout and .err file. Subsequent steps have no passing evidence after interruption. Inspect active processes before retrying. The study journal is resumable. Use [same-host isolation](REPRODUCTION.md) separately. Do not treat replay as new inference.

For targeted checks after both builds, run the following commands.

```bash
python3 -B "$a/research/verdict_control.py"
python3 -B "$a/research/wire_check.py" "$a"/.build/forgetproof-{reference,verified}
python3 -B -m unittest applications.forgetproof.research.{authority_check,group_check}
python3 -B -m applications.forgetproof.research.benchmark
python3 -B "$a/desktop/package.py"
```

The archive is a private source companion. Shipping a linked toolchain payload would require further third-party rights review. Instead the package pins the separately installed verified binary and includes selected source files, root license and notice, evidence and a shell demo. Test extraction adds a copy of the designated binary to a clean directory, checks both manifests and executes the demo. Use the pinned checkout for the complete source tree and dependency notices. Never share the archive or raw logs.

## Recovery, retention and threats

Assume the compiler front end, kernels, OS model, trusted checkout, cache owner, host policy binding and storage work as documented. Linux syscall semantics are modeled. WSL2, hardware, administrator actions, physical durability, human consent and model behavior remain outside those proofs. The [authority guide](AUTHORITY.md) explains compare-and-swap and retries. A nonzero exit, invalid response, timeout or missing authority cancels use of the whole batch. After an uncertain commit retry the identical request ID, then reacquire the current head. Never reenroll automatically. Treat authority rollback as loss of assurance. Stop and reconcile against a trusted independent record before resuming.

Keep receipts, keys and databases private. Retry receipts grow with committed operations. No automatic deletion or bounded deduplication window is assumed. A checkpoint still reveals derived state. Test fixtures, synthetic scores and sanitized agent calls remain in Git. Local model responses, build logs, caches, test exports and archives remain local. To clean up, stop the viewer and remove only reviewed disposable suite directories or exported cases. Keep compiler receipts, isolated toolchain, study journal and authoritative storage. Deleting files does not guarantee erasure.

## Open Research Release changes

Since the initial F1 simulator, this release adds D1, W1, G2, canonical model proofs, native trace contracts, local authority recovery, MCP and model evaluation, independent replay, visual comparison and a source evaluation kit. [Results](RESULTS.md) contains historical evidence. [Current proof scope](PROOF_MAP.md) takes precedence over historical limitations.

## Independent decoder in the private kit

After validating the ZIP digest and installing the pinned executable as described in README.txt, run `bash run.sh --sessions` from the extracted directory with Python 3.12. It checks the manifest and binary, then compares the decoder with the installed executable on [4,316 synthetic sessions](BENCHMARKS.md#whole-session-differential-check). The default `bash run.sh` still runs the quick demo. The full checkout tests both compiler modes.

### Frozen validation runs

The default suite requires study.jsonl, validation-qwen.jsonl and validation-gpt.jsonl in the private .build directory. Preserve these inputs. To complete missing study rows only, use the following from the repository root after configuring the local weights and inference environment.

```bash
py=applications/forgetproof/.build/inference/bin/python
"$py" -B -m applications.forgetproof.research.generations qwen
"$py" -B -m applications.forgetproof.research.generations gpt
python3 -B -m applications.forgetproof.research.validation | cmp - applications/forgetproof/research/validation_results.json
```

The suite checks the workflow, decision partitions, counterexamples and aggregate equality. A change in regenerated completions may change scores even with the same settings. Investigate discrepancies before accepting a new run. Keep raw responses private.
