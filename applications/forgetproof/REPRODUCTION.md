# Same-host isolated reproduction

Run `applications/forgetproof/desktop/isolate.sh` with a full pinned commit from the repository root. The first run creates a new clone under the ignored application build directory with Git's local copy optimization disabled. Only committed Git objects enter the checkout. The final evaluation also uses the local generation journal as fixed, private test input. Install the primary binaries and complete both local studies and build the workflow per [its guide](workflow/README.md) first. The wrapper uses a separate home, temp directory, Rustup, Cargo, Bazel, AnTT and Python environments. No other memory-intensive build may run concurrently. Allow several hours. Use the same command with an additional resume argument for another revision of the same toolchain. The desktop verifier checks the compiler hash and source identity. Do not reuse an unrelated toolchain.

```bash
applications/forgetproof/desktop/isolate.sh "$(git rev-parse HEAD)"
applications/forgetproof/desktop/isolate.sh "$(git rev-parse HEAD)" resume
```

The following run used an intermediate version of the application. The isolated setup fetched its dependencies, then bootstrapped from source. Rustup noted the deliberate home override. The build completed with ordinary user permissions. During the run one-minute guest samples showed at least 33,330 MiB available and no swap use. Stages 4 and 5 compared equal, the cat smoke test passed and the compiler SHA-256 matched the original.

| Item | SHA-256, identical across builds |
|---|---|
| Toolchain source identity | 26714e60ec36d293313168bbd0eb48dbaf67f7147762a81d00396f30463e40a7 |
| Compiler | f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0 |
| Stage 0 executable | 2c0a8d92300320d86158770dbf28c1599ccf62c1d3932bb56413c36e02ca5ffc |
| Proof-enabled executable | f902617ee791e40684e09e5b2cd83956ab71ca4e938fcaeb21e8f13f0048a225 |

The 87,912-byte executable equaled its verdict and no additional axioms were reported. Each build passed 31 tests. Both kernels accepted 38 policy declarations, 75 research declarations and 43 translated obligations. All three compiler mutations failed for the expected return goals. The D1 replay and seed 24019 wire results matched. The authority socket test failed under a private TMPDIR because the client could not traverse its parents. Rerunning that test under /tmp passed, including denied access to the protected database. The harness now explicitly selects /tmp for this test. The SDK handshake and recorded agent replay passed. Original benchmark families, all expanded trial results and long-stream bytes matched. Timings were collected separately. Live inference was performed in the original environment. This evidence concerns a pinned intermediate revision. It does not demonstrate hardware independence or external review.

The original v0.2.0 harness ran 31 checks in the isolated checkout, installed a dedicated Playwright runtime and compared compiler, reference, verified and verdict bytes plus native theorem and workflow artifacts. The three private journals are copied as fixed measurement inputs, analogous to replaying the sanitized agent transcript. They are never committed or packaged. Rescoring does not count as independent regeneration. The [validation record](PROGRESS.md) summarizes the historical run. Re-run the steps for any new checkout.

The standalone suite also checks a [combined recovery scenario](AGENT_DEMO.md#withdrawal-across-recovery). Record the actual steps from report.json for each run.
