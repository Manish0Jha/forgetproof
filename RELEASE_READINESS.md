# Open Research Release · Review checklist

ForgetProof v0.2.0 is a source-first Open Research Release. Preserve the exact revision and run evidence in a separate release record. Historical measurements are in [PROGRESS.md](applications/forgetproof/PROGRESS.md). A successful walkthrough alone covers only Python.

| Evaluation | Environment and procedure |
|---|---|
| Public deterministic checks | Python 3.11+ standard library. Run `python3 tools/validate.py --public`. The walkthrough was exercised on Ubuntu WSL2 Python 3.12 and Windows Python 3.13. macOS compatibility remains untested. |
| Browser simulation | Open [the site](docs/index.html) locally. [Chromium regression](PAGES.md#browser-regression) covers six sizes from 375 to 1920 pixels, file and project paths. JavaScript simulates policy transitions. |
| Proof-enabled application | Ubuntu 24.04 x86-64 with AVX2, at least 32 GiB RAM and hours for bootstrap. Follow [the build](BUILD.md#native-build) and [native regression matrix](BUILD.md#native-regression-matrix) sequentially. Original testing used WSL2. |
| Research | [Full study](BUILD.md#full-study) requires additional local dependencies, WSL identities and either three private journals for rescoring or compatible CPU models for generation. Preserve invalid results. |

## Distribution terms

Distribute the source with [LICENSE](LICENSE) and [NOTICE](NOTICE). The Open Research Release is provided as is, without warranty, subject to applicable law and any written agreement. Users assess suitability and assume the risks of use. No support service, fixes or maintenance schedule are promised. See sections 7–9 of the license and the [security reporting process](SECURITY.md).

## Before publication

1. Clone the exact candidate into an empty directory. Run the offline checks and compare both native modes, supported wire formats, interrupted writes, replay and workflow. Record any compiler reuse.
2. Confirm theorems, both byte comparisons and six intended semantic failures. Review the [proof map](applications/forgetproof/PROOF_MAP.md). Partial correctness assumes the modeled environment. The [129-bit count](applications/forgetproof/research/MINIMALITY.md) is separately derived.
3. Check the [paired evidence](applications/forgetproof/research/FINAL_RESULTS.md) including abstentions, exact baselines and malformed output. Repeat browser checks with native parity. Review mobile and desktop screenshots.
4. Inspect history, contributor identities, assets and [notices](DEPENDENCIES.md). Keep binaries, journals, caches and logs private. Extract the source package in an empty directory and check its manifest and public validation.
5. Review the actual merge tree and branch protections. Repeat smoke tests on merged main. Visibility, Pages and publication are separate owner decisions.

The host must provide current authenticated state and discard failed batches. There is no atomic external effect, physical erasure or production assurance. The study uses synthetic cases on one workstation. Independent hardware reproduction, external proof review and robustness to alternate model prompts remain open.

## Local artifacts

Run `python3 tools/source_package.py` on Linux from a reviewed clean Git checkout. It creates a ZIP under the root .build directory, includes REVISION and SHA256SUMS, extracts it and runs public validation. Compare the external archive hash before extraction and run `sha256sum -c SHA256SUMS` inside. Run `python3 quickstart.py` or open docs/index.html. Use a Git checkout of REVISION for native builds because the wrapper checks Git provenance. The [evaluation kit](applications/forgetproof/OPERATIONS.md) separately binds a local executable hash and tests extraction with that executable supplied privately. Neither package redistributes binaries.

## Standalone validation record

On 20 December 2026 the standalone website and application at [baedf884a97b](https://github.com/Manish0Jha/forgetproof/commit/baedf884a97b7712d3fc3935063ba1216fd2780f) passed a fresh clone on Ubuntu 24.04 WSL2 x86-64. The earlier 31-step result in the historical record describes an earlier suite. This run completed **32 of 32 steps**, including the recovery demo. Later documentation edits have their own revision-specific evidence alongside the local release archives.

| Check | Observed result |
|---|---|
| Offline walkthrough and validation | Eight unit tests, 1,024 histories, 8,192 decisions and 40,008 rank checks passed |
| Isolated setup | Fresh dependencies, caches, SDK and Chromium. Reused the validated compiler after pinned source, stage and digest comparisons |
| Native and formal | Rebuilt AnTT, reference and proof-enabled programs and ordered workflow. Both executable/verdict pairs matched. Six negative controls were rejected |
| Replay | 4,316 synthetic sessions per native mode matched independent replay |
| Website | Chromium passed six widths each offline and under a local project path. All 37 HTML pages and local links checked at two widths |
| Packaging | Both source archives matched a second build byte for byte and passed extraction checks |

The suite rescored existing synthetic journals. It did not regenerate the model answers or establish independent reproduction. See the [reproduction guide](docs/reproduce.txt) and [historical artifact identities](applications/forgetproof/PROGRESS.md#original-artifact-identities). For any new evaluation, record the exact commit separately from the version number.
