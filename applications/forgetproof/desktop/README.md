# Build on Windows with Ubuntu WSL2

Use [the standalone build guide](../../../BUILD.md) to set up your checkout and fetch the pinned public toolchain. The [operations guide](../OPERATIONS.md) covers optional inference, browser automation and the evaluation kit.

Start in PowerShell with `wsl.exe -d Ubuntu --cd ~`. Work in the Linux filesystem as a regular user. Run each step separately and check the exit status.

| Command | Success criteria |
|---|---|
| `check` | x86-64 Linux with AVX2, memory for bootstrap, readable source tree and intact symlinks. Also check Windows free space and Ubuntu's Python version. |
| `setup` | Installs missing Ubuntu packages, checks Python 3.11+, verifies the Rustup and Bazel downloads and resolves all three Bazel targets. Rust nightly 2026-08-15 with the musl target and Bazel 9.3.1 live under `~/rattle-home/tools`. Network access is required. |
| `reference` | Both AnTT kernels, MIR checks, negative controls, Python and native tests, host checks and demo pass. This uses the execution-only Stage 0 path. |
| `build` | Upstream bootstrap compares stages 4 and 5, installs `rattle/build/rattle` and runs the upstream cat example. Keep Windows awake and the terminal open. Allow several hours. One quiet hour can be normal. |
| `verify` | Checks the saved compiler hash and source identity, then runs `native.sh verified` with the same application tests. There is no fallback to Stage 0. |

For a long build, keep the process alive and inspect its log before retrying. Logs, compiler checksum and source identifier stay under `applications/forgetproof/.build/desktop/`. A completed compiler can be reused across edits to the application. A new bootstrap restarts the upstream stages. Preserve any existing compiler of unknown provenance and use a fresh trusted checkout when needed. The wrapper refuses changes to the three toolchain source trees. The Python demo does not require the toolchain.

### Current evidence

The trusted compiler and proof-enabled checks have been run in the original study. See [current coverage](../PROOF_MAP.md), [suite and cleanup](../OPERATIONS.md) and [same-host replication](../REPRODUCTION.md). Preserve compiler receipts and use an isolated cache for separate validation. Do not use remote execution or inference.
