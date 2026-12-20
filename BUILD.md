# From a clean checkout to a verified run

Choose the smallest experiment that answers your question. Commands assume the repository root and an ordinary user account. No credentials or model weights are needed for the first three paths.

| Goal | Requirements | Start |
|---|---|---|
| Explore a $1 purchase | Modern browser | Open [docs/index.html](docs/index.html) from the downloaded checkout |
| Reproduce the restart example and unit tests | Python 3.11 or 3.12, standard library | `python3 quickstart.py` |
| Check an existing original executable | Trusted v0.2.0 binary, Ubuntu x86-64, AVX2 | `./tools/demo-verified.sh /absolute/path/to/forgetproof-verified` |
| Build native code and check contracts | Ubuntu 24.04 x86-64, AVX2, Git, Bash, network and RAM | [Native build](#native-build) |
| Reproduce the entire study | Ubuntu WSL2 with Windows interop, Python 3.12, local model weights | [Full study](#full-study) |

## Python walkthrough

On Windows, use `py -3.12 quickstart.py`. On macOS or Linux, use `python3 quickstart.py`. No package installation is needed. The first example compares a saved permission with a deliberately broken summary. The independent decoder then starts a second process using only the serialized checkpoint and future events. It compares the result to full replay and runs the unit tests.

```text
Saved F1 5 500000 300000 0
After restart: DENY 6  /  DENY 8  /  ALLOW 10  /  DENY 11  /  F1 11 600000 600000 1
```

Fields after F1 are event position, cap in cents, spent cents and permission. A limit change alone cannot restore permission. The third purchase follows an explicit grant. The last cent exceeds the cap.

Run individual checks or request machine-readable output with these commands.

```bash
python3 -B -m applications.forgetproof demo --json
python3 -B -m unittest discover -s applications/forgetproof/tests -p 'test_*.py' -v
python3 -B -m applications.forgetproof.research.quotient
```

The Python checks illustrate the semantics. Only the native path builds the Rattle verdict. The [protocol](applications/forgetproof/PROTOCOL.md) defines valid records and failure handling.

## Native build

The original build used Ubuntu 24.04 under WSL2 with 47 GiB of RAM visible to Linux, 12 GiB of swap and 20 logical CPUs. Budget several hours for the first bootstrap. The preflight checks architecture and available memory. A 32 GiB machine can be tight. Check both guest disk and Windows backing drive space. Work in the Linux filesystem, such as `~/forgetproof`, with no spaces in the path. On Windows enter `wsl.exe -d Ubuntu --cd ~` from PowerShell before cloning. Do not use a Windows-extracted ZIP for a Linux build.

The standalone checkout keeps the module path `applications/forgetproof` so that proof imports, fixtures and program sources match the original study. A helper fetches [anthropics/rattle at the pinned commit](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56) into the ignored `.rattle-upstream` directory and links its `rattle`, `antt` and `x86-model` trees. Inspect [the helper](tools/fetch-rattle.sh) and [setup](applications/forgetproof/desktop/rattle-wsl.sh) first. Setup can use sudo to install missing Ubuntu packages. It checks the downloaded Rustup and Bazel digests, uses Rust nightly 2026-08-15 and Bazel 9.3.1, and installs tools under `~/rattle-home/tools`.

Run one command at a time. Stop on failure and preserve the logs.

```bash
./tools/fetch-rattle.sh
a=applications/forgetproof
fp="$a/desktop/rattle-wsl.sh"
"$fp" check
"$fp" setup
"$fp" reference
"$fp" build
"$fp" verify
```

- `reference` builds the execution-only program and checks the mathematical models with both AnTT kernels. This path has no native verdict.
- `build` bootstraps the compiler from source and runs the upstream smoke test. Leave the shell open and the workstation awake. Avoid concurrent compilers.
- `verify` checks the compiler receipt and builds the proof-enabled native program. Reuse a recorded compiler only with the matching source checkout.

### Compare bytes and run a real restart

```bash
a=applications/forgetproof
cmp "$a/.build/forgetproof-verified" "$a/bazel-bin/native/forgetproof.verdict" &&
  test -s "$a/bazel-bin/native/forgetproof.theorem" &&
  "$a/demo.sh" "$a/.build/forgetproof-verified"
```

Expect the same four decisions shown above. Use [the proof map](applications/forgetproof/PROOF_MAP.md) to inspect what the theorem assumes. The [study record](applications/forgetproof/PROGRESS.md) includes the original binary hashes. The optional `tools/demo-verified.sh` checks an existing trusted binary against that specific historical digest before execution. Never execute an unknown download based on a checksum alone.

### Local viewer and additional checks

```bash
python3 -B -m applications.forgetproof.visual.server
```

Open http://127.0.0.1:8765 in your browser and follow [the walkthrough](applications/forgetproof/DEMO.md). Stop with Ctrl+C. This viewer invokes the native program. The static explainer in `docs/` runs a separate browser simulation.

After reference and verify, run `python3 -B -m applications.forgetproof.research.session_check` to compare both binaries on 4,316 synthetic sessions each. See [ordered approvals](applications/forgetproof/workflow/README.md) for the second Rattle executable.

## Full study

The original research harness uses Windows interop to check workstation identity and exercise a second Linux UID. These checks require Ubuntu WSL2, its default distribution name `Ubuntu` and `hostname.exe` available in PATH. A dedicated workstation is recommended. Use synthetic data only. The Windows user must be authorized to start the WSL test client under the existing `nobody` account.

1. On the authorized workstation, inspect `hostname.exe` from WSL. Set `export FORGETPROOF_HOST='your-approved-computer-name'` to the intended computer name. The check guards against accidental use of a different host. It provides no authentication. Keep the setting local.
2. Complete both native builds and use [OPERATIONS.md](applications/forgetproof/OPERATIONS.md) to install the SDK, optional browser tooling and CPU inference runtime. Set `FP_GGUF` and `FP_GPT` to your own local model files. Check the required SHA-256 values in [local_model.py](applications/forgetproof/research/local_model.py) and [generations.py](applications/forgetproof/research/generations.py). Model files are excluded.
3. Use `python3 -B applications/forgetproof/desktop/suite.py --live` to generate missing inputs and run the study. The default mode requires three existing local journals. A fresh clone has none. Do not infer a pass if any prerequisite is missing. Keep local completions and credentials out of Git.
4. The suite compares deterministic aggregates with the original data. Different model runtime output may change results. Preserve unexpected outcomes and report the difference. [Isolation](applications/forgetproof/REPRODUCTION.md) reuses frozen journals on the same host.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Python cannot import applications | Open the checkout root containing `quickstart.py`. Use Python 3.11+ and avoid running package files directly. |
| Permission denied or shell reports carriage returns | Clone from inside Linux with Git. Confirm executable bits and LF line endings. |
| Toolchain missing or source ID mismatch | Run `./tools/fetch-rattle.sh --check`. Inspect local changes and checkout identity before continuing. Preserve existing toolchains. |
| A process appears idle | Inspect `applications/forgetproof/.build/desktop/`, available memory, swap and disk. A second bootstrap can exhaust memory. |
| A model, journal or WSL dependency is unavailable | Use the Python, native or browser walkthrough independently. Full study coverage stays incomplete. |
| A verdict comparison fails or an I/O error occurs | Stop. Discard the whole batch, including any apparent approval, and inspect [recovery assumptions](applications/forgetproof/AUTHORITY.md). |

## Offline public validation

From the checkout root, run `python3 quickstart.py --doctor` then `python3 tools/validate.py --public` (in PowerShell substitute `py -3.13` for `python3`). The command checks restart fixtures, unit tests, finite partitions, local Markdown links and six storage ceilings. It uses the Python line decoder in place of the executable and compares transitions to invoice replay, regenerating the deterministic study arms. The recorded model counters receive arithmetic checks only. Python 3.12 on Ubuntu is the original experiment environment. Different zlib implementations can affect compressed byte counts. Investigate mismatches without overwriting evidence.

## Native regression matrix

After both builds, run these steps from the root. The semantic controls build temporary targets and succeed only on the expected compiler diagnostics.

```bash
a=applications/forgetproof
(cd "$a" && .build/desktop/fp-bazel build --jobs=2 //workflow:workflow)
python3 -B "$a/desktop/assumptions.py"
python3 -B "$a/research/verdict_control.py"
python3 -B "$a/research/wire_check.py" "$a"/.build/forgetproof-{reference,verified}
python3 -B -m applications.forgetproof.research.session_check
python3 -B -m applications.forgetproof.research.workflow_check
python3 -B -m applications.forgetproof.research.falsify
python3 -B -m applications.forgetproof.research.disclosure_check "$a/.build/forgetproof-verified"
python3 -B -m applications.forgetproof.research.recovery_demo
python3 -B -m applications.forgetproof.research.benchmark
```

The pinned [Bazel rules](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/bazel/rules.bzl) declare a verdict axiom report for conditional foreign binaries or an ordinary binary with explicit logic axioms. Neither applies here. The application libraries produce theorems without verdict reports. Check four nonempty theorems, both verdicts, target configuration and source annotations. Unexpected reports require review even if empty. These checks supplement the successful build. They cannot establish soundness of the toolchain.

### Reusing an isolated bootstrap

For a second application checkout on the same trusted workstation, use fresh upstream sources and setup first. A previously validated isolated bootstrap can supply the compiler. Compare its recorded source identity with the wrapper check, confirm the stage comparison and cat test in the original build log, then compare both stage executables and the installed compiler with the [recorded digest](applications/forgetproof/PROGRESS.md). Never trust an unverified executable or a receipt from a different source tree. Preserve any existing installation.

For an empty destination only, set `previous` to the absolute path of the trusted checkout. Run from the new root after setup.

```bash
(
set -eu
a=applications/forgetproof
base="$a/.build/desktop"
test ! -e rattle/build/rattle
test ! -e "$base/compiler.source"
test ! -e "$base/compiler.sha256"
test "$(cat "$previous/$base/compiler.source")" = 26714e60ec36d293313168bbd0eb48dbaf67f7147762a81d00396f30463e40a7
(cd "$previous/rattle" && sha256sum --check "$previous/$base/compiler.sha256" &&
  cmp build/stage4/rattle build/stage5/rattle && cmp build/stage5/rattle build/rattle)
echo "f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0  $previous/rattle/build/rattle" | sha256sum -c -
mkdir -p rattle/build "$base"
install -m 700 "$previous/rattle/build/rattle" rattle/build/
install -m 600 "$previous/$base"/compiler.{source,sha256} "$base/"
"$a/desktop/rattle-wsl.sh" build
)
```

Run reference and verify in the new checkout. This path rechecks the compiler receipt and upstream smoke test while rebuilding application artifacts. Report the reuse explicitly. Omit the copy procedure for a fresh bootstrap.
