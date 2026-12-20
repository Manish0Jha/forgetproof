# ForgetProof results

> Historical record. Use [current instructions](README.md), [the acceptance table](PROGRESS.md) and [the verified trace contract](PROOF_MAP.md) for this preview.

[Quick start and stream format](README.md) · [Policy](formal/src/lib.rt) · [Command-line program](native/src/main.rt) · [AnTT](formal/specs/Lib.antt) · [Native tests](native/check.py)

The first implementation was a Python prototype. The compiler sources match the import of `anthropics/rattle` at `3237c1496`. The application runs as a native Rattle executable. The desktop proof-enabled build passed. See the desktop evidence below for scope and remaining gaps.

## Earlier cloud handoff and research checks

These research changes extended the initial F1 prototype. Follow the [WSL2 guide](desktop/README.md) for the current setup. The cloud reference run used the pinned AnTT release tools, two jobs and a fresh work directory. `applications/forgetproof/native.sh reference` passed 5 Python tests, 10 native tests, 8 host tests and the demo. The current reference executable is 90,112 bytes. The size and timing measurements later in this document describe the earlier F1-only build.

- Both AnTT kernels accepted the original 38 declarations and 39 additional [research declarations](research/theory/src/), with no holes and the native natural-number extension. `all_futures` shows that matching effective capacity, raw headroom, effective spend and actual spend suffices for equal decisions over any finite legal continuation. The executable has a finite sequence counter.
- [Codec](research/theory/src/Codec.antt) proves an F1 decimal round trip for encoded 64-bit fields and connects it to modeled replay in `serialized_restart`. Decoding is defined on the encoder's output. A proof for the actual byte parser and malformed inputs remains open.
- [Gates](research/theory/src/Gates.antt) proves that withdrawing either D1 permission blocks releases after any sequence without a regrant of that permission. The [executable tests](native/check_host.py) check all 15 restart points in the 14-event fixture, boundary amounts, rejected edits, token integrity, stale or substituted state and simultaneous writers. The host and storage assumptions are described in the [README](OPERATIONS.md#recovery-retention-and-threats).
- The [MIR extractor](research/mir.py) translates the emitted Stage 0 scalar policy into 34 return-path and nine arithmetic obligations. Both kernels accepted all 43. Inspect `.build/PolicyPaths.antt` after a reference run. The [negative controls](research/mutations.py) changed the revoke tag and the exact-balance comparison. AnTT refused the corresponding claims and the extractor rejected an unsupported instruction. The translator, its treatment of the purchase call and its correspondence to MIR semantics are trusted. Coverage is limited to `purchase`, `step`, `capacity` and `gap`, excluding the D1 driver, I/O, borrow checking and generated machine code.

## Run the experiment

From the repository root on an x86-64 Linux system, use Python 3.11+, Bash, GNU utilities and the Rust toolchain pinned in [antt](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/rust-toolchain.toml).

```sh
applications/forgetproof/native.sh reference
applications/forgetproof/demo.sh
```

On the first run the script uses `cargo build --locked --release -j 2 -p antt -p antt-core` in `antt/`. To reuse a trusted build of both tools from this exact revision, set `ANTT` and `ANTT_CORE` to their absolute executable paths. The build uses a fresh AnTT cache and a new work directory. It installs the tested executable under `.build/forgetproof-reference`. You can rerun the native tests independently.

```sh
python3 -B -m applications.forgetproof.native.check applications/forgetproof/.build/forgetproof-reference -v
```

## Native results

The [Rattle engine](formal/src/lib.rt) and [streaming main](native/src/main.rt) handle event ordering, authorization, limit changes, spending, checkpoint parsing and serialization. The program makes one pass with a fixed number of integer fields. No Python code runs in the executable. The Python replay oracle recomputes spending independently.

| Check | Observed result |
|---|---|
| Fresh process with only the saved state and future requests | Denied requests 6 and 8 through a limit increase. Authorized 10 after regrant. Denied 11 at the cap. All outputs matched uninterrupted replay. |
| Flip permission in the saved state | Request 6 changed from denied to allowed. The diagnostic generated a one-cent witness. |
| Preserve headroom but erase spending | A grant, a limit of one cent and a one-cent purchase distinguish the two states. |
| All four-event histories over grant, revoke, limit 2 and buy 1 | 256 histories × 5 restart boundaries. All 1,280 checks matched replay, including the final state. |
| Counterexample search | Among 324 ordered pairs of small states, 94 required one event, 172 required two and 24 required three. The remaining 34 had no witness in the bounded search. Every reported witness replayed to opposite purchase decisions. |
| Limit changes and representational limits | Passed lowering below past spend, restoring, exact-cap approval, denied addition beyond 64 bits and exhaustion of the sequence counter. |
| Error paths | Rejected malformed, truncated, duplicate, out-of-sequence and overflowing records, illegal amounts and unsupported versions. Failed writes to `/dev/full` returned exit 1. |
| Long streams | Replayed a 1,000-event stream with seed 712 at six cut points. A separate five-event fixture extended by 995 denied requests used 9,899 input bytes and a 24-byte checkpoint. This comparison excludes emitted decisions and audit storage. |

The independent breadth-first search ranges over all capacities and spent amounts 0 through 2, both permissions, limit edits 0 through 3, purchases 1 through 3, grants and revocations, to depth three. Its counts characterize this test domain.

### Memory and build boundary

The machine had a 16 GiB cgroup memory limit, no swap and four CPUs worth of quota. Rattle's [reference compiler](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/reference/stage0/README.md) can emit x86-64 machine code without a self-hosted compiler. It documents a 17 GB step to resolve `std` regardless of per-job settings. We avoid that step by supplying [minimal language items and a one-byte Linux adapter](native/reference/). The adapter uses two raw system calls. The standard build instead uses [std::io](native/channel/src/lib.rt). Both paths compile the same policy, parser, checkpoint writer, and diagnostics.

With the two pinned release AnTT tools already built, a clean two-job reference build including all 5 Python and 10 native tests took 118 seconds. Summing resident sizes across the build process group every 200 ms gave a sampled peak of 1,269,141,504 bytes (about 1.18 GiB). This excludes Cargo compilation of AnTT and is a measurement for this run only. A separate run with a different cache produced the same 77,824-byte executable.

Stage 0 requires `--unproved`. It checks the bootstrap backend theorem, then emits code without checking the application contracts or borrows. The build fails if any item is skipped or any function is left as a stub. The execution test checks actual output. Use the native reference build for local experiments on synthetic input only.

### Mathematical checks

```sh
applications/forgetproof/native.sh model
antt check --no-cache -j 2 applications/forgetproof/formal/specs
```

The second command assumes the pinned release `antt` on PATH. AnTT accepted all 38 declarations in the same [specification](formal/specs/Lib.antt) used by the policy contracts. A fresh elaboration and both kernels passed, with 3,707 items including imports, zero holes, the native natural-number extension and no added axioms.

- `same_decisions` proves equality of replay and incremental decisions by induction on a finite continuation.
- `accepted_event`, `wrong_cursor` and `restart` connect the modeled transaction interface to that history model. For valid future events numbered consecutively from a restored cursor, `restart` gives both the replayed decisions and the final state.
- `room` and `fits` establish the overflow-safe spending test and bound a successful addition by the cap.
- `separates` and `smallest` show that for unequal effective capacities the smaller capacity plus one is a distinguishing purchase and all smaller positive purchases agree. The multi-event search was cross-checked by execution.

Three deliberate edits to a disposable copy failed. Re-enabling purchases on revocation broke `revoked`. Changing the revoke tag from 82 to 84 broke `accepted_event`. Requiring a strict inequality at the balance boundary broke `room`.

### Earlier cloud verification attempt

Bazel 9.3.1 analyzed both targets with `bazel build --nobuild --jobs=2 //native:forgetproof //formal:policy` from this folder. The ordinary build stopped at the missing input `@@rattle+//:build/rattle`. That earlier run obtained no Rattle verdict. The AnTT checks leave the implementation, machine-level behavior, I/O and textual serialization outside their scope. The current top-level I/O entry point is unconfined. Even a successful regular build would still need an explicit I/O claim for a proof of the complete byte stream.

To run the normal compiler, build it once from the [same checkout](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source) on a trusted x86-64 Linux host with at least 32 GiB, or reuse that exact trusted compiler binary at `rattle/build/rattle`. The repo estimates four to six hours for a bootstrap on 12 cores. With rustup, gcc and Bazelisk installed, from the repository root run

```sh
(cd antt && rustup target add x86_64-unknown-linux-musl)
(cd rattle && ./bootstrap.sh)
applications/forgetproof/native.sh verified
```

The verified path requires the normal Bazel build to pass before running the same behavioral suite. It does not fall back to the reference build. To inspect any remaining obligations, run `bazel run //formal:policy.dev` and `bazel run //native:forgetproof.dev` from this folder. Next, connect the modeled serialization round trip to the implementation and state a whole-program I/O claim covering success, invalid input and partial writes. Review [the trusted base](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) before interpreting a verdict.

## M1 · One-minute walkthrough

From the repository root on this branch, using Python 3.11 or newer, run

```sh
python3 -B -m applications.forgetproof demo
python3 -B -m applications.forgetproof demo --json
python3 -B -m unittest discover -s applications/forgetproof/tests -p 'test_*.py'
```

On the five-event fixture, the account retains 200,000 cents of spending headroom. Automatic spending is revoked. The 100-cent request is denied. A summary that forgets revocation accepts it.

The breadth-first comparison visits 155 nonempty continuations over five events through depth three. The good snapshot agrees on decisions and state. The permission defect is visible in one event. A summary retaining only remaining funds diverges after a grant, a limit change and a purchase. A separate enabled-account test verifies the shorter two-step witness.

For 1,000 synthetic events with repeated denials, canonical JSON used 41,909 bytes for history and 104 for the final snapshot. This is a policy-state comparison, with no preservation of audit history or natural language. The automated tests include all 256 length-four histories in a smaller alphabet, restoring at each of five boundaries.

### Checks

All 5 [tests](tests/) passed on CPython 3.12.14. Two consecutive JSON runs produced identical bytes. The tests also lower and restore the limit, preserve revocation through a limit change and then spend exactly the balance after a grant. A duplicate, a gap, a negative purchase and an unknown snapshot version all fail validation.

## Desktop evidence, 2026-12-19

Ubuntu WSL2 kernel 6.6.87.1, Python 3.12.3, 20 logical CPUs, 47 GiB RAM. The upstream machine model assumes Linux 6.18 behavior. Compatibility of this guest with that model remains an assumption.

In the first desktop run the wrapper's reference action finished in about 21 minutes including 17m34s of Cargo work. Both kernels accepted 38 policy, 39 research and 43 translated declarations. Both semantic mutations failed as intended. The 5 Python, 10 native and 8 host tests and demo passed. Stage 0 SHA-256 was cfa31e424273d49a68bf6b1c8d9a2d17d67eb2706143209eb4a1acb615d8941a. The chained bootstrap began at 09:38:09 PST.

### Finite horizons

The expanded [theory](research/theory/src/Lib.antt) passed a fresh two-kernel check with 47 research declarations and 5,564 items including imports. Reproduce with the model action above. For legal F1 histories whose combined length fits u64, reachable_restart derives the cursor and field bounds from history. exhausted rejects every representable next sequence at the maximum. finite_none proves equal decision streams if every probe that fits in the remaining horizon has zero gap. No probe is required for zero remaining events. One needs equal capacity, two also need equal raw headroom and effective spend, and three additionally need equal spend. These are sufficient conditions in the model. The connection to W1 output is tested.

The expanded check_host module passed 10 tests on the reference binary. These include three pairs at four horizons, strict prefixes of maximal F1 and D1 checkpoints and invalid successors at exhaustion. This does not establish parser correctness for arbitrary bytes.

### Canonical F1 acceptance and interrupted writes

The [canonical validator](research/theory/src/Canonical.antt) compares the original bytes to the encoding of the decoded tuple after range and empty-cursor checks. sound establishes that every accepted input equals that encoding and passes the field checks. complete accepts the encoding of every allowed tuple. Both kernels checked all 54 research declarations (5,582 items including imports) using a fresh cache. This abstract validator can scan unbounded naturals. It has a different algorithm from the streaming parser.

All 16 host tests passed on the reference executable. Each of 3,060 single-byte replacements of the LF-terminated F1 5 40 9 0 agreed with the independent host framing validator, including valid edits. A child-only file size limit interrupted output at each of 21 positions in an approval and checkpoint response. Every attempt returned exit 1 and the exact output prefix. This is Linux fault injection with SIGXFSZ ignored. It covers one response and assumes that callers discard partial output.

### Compiler bootstrap completed

The desktop build from the bootstrap milestone ran from 09:38 to 13:27 PST including the cat smoke test. Stages 4 and 5 matched byte for byte. The wrapper recorded compiler SHA-256 f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0 and toolchain source ID 26714e60ec36d293313168bbd0eb48dbaf67f7147762a81d00396f30463e40a7. The 59-action cat build ran successfully. One-minute guest samples through the smoke test showed a minimum of 32,342 MiB available and no swap usage. These are whole-guest samples, not process peaks.

The idle Bazel server retained descriptor 9 on the desktop lock after cat exited. No verify log appeared. Confirmed the sole holder with fuser and /proc, then used Bazel shutdown in the rattle workspace. The wrapper now keeps the lock itself and closes that descriptor for the smoke test and verified child. The installed compiler can be reused.

### Desktop proof-enabled build

After bootstrap the desktop verify action checked the recorded compiler source and hash and built //formal:policy and //native:forgetproof in 75 actions. The policy and application theorem files were nonempty. The published binary matched native/forgetproof.verdict byte for byte. There was no reported axiom or .verdict.axioms file. The executable SHA-256 was e1a869ef34eb4a0fc72e72d40d0136a8dc9f69639e1274491e901ec94577549b. All 5 Python, 10 native and 16 host tests and the demo passed. Benchmark metrics matched Stage 0. This supersedes the cloud build failure.

The next revision adds total functions for continuation digit validation, decimal digit output and the D1 transition. During development the first native build stopped at missing bindings after a misplaced edit. Restoring the parser block exposed an untyped AnTT tuple, which was annotated. The standalone D1 lemmas needed the path equality refl import. No proof settings or existing obligations were relaxed.

To reproduce the compiler-level negative control after desktop verification, run `python3 -B applications/forgetproof/research/verdict_control.py`. In a temporary package the unchanged policy proved. Replacing the exact-balance comparison with strict inequality failed purchase-returns with a counterexample. The compiler's example uses zero cents, which the helper accepts but the stream rejects. A legal one-cent purchase at a one-cent enabled limit with zero spent exposes the same defect.

### Strengthened contracts and final replication

The reference and verify actions each passed 5 Python, 10 native and 16 host tests plus the demo after the contract changes. The two Stage 0 semantic mutations were rejected. The native verdict matched the installed proof-enabled executable (87,864 bytes) byte for byte, with no reported additional axioms. The lock was free after verify.

| Executable | SHA-256 |
|---|---|
| Reference | abb57e58c87ae9dc366a794bf88318280049719c6b763432611c3d05afe9b8ac |
| Proof-enabled | 2498eaa8a424511519ca06349963c1c0d8cd867c00e5e2efb228b0549d8cffd6 |

Both AnTT kernels accepted the 38 policy declarations, the expanded 66 research declarations (5,615 items with imports) and 43 translated MIR obligations. The research project imports the [native contract definitions](native/specs/Lib.antt) directly. [strict_field](research/theory/src/Codec.antt) uses the continuation digit contract to prove exact parsing of an encoded u64 field followed by a space and arbitrary tail. [send_contract and denied_after_withdrawal](research/theory/src/Gates.antt) connect the D1 transition contract to the gate model for positive requests. The compiler checks the native implementations against these contracts. It also checks the output digit calculation at a positive place. Its proof of the policy step covers wrong sequence numbers and successful updates under the formal contract.

The result still relies on correct orchestration of the unconfined read and write loops. The checks above establish neither a whole-stream I/O theorem nor formal verification of the Python host, MCP client or storage layer. See [the upstream trust boundary](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) and [backend limits](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/backend/refinement/README.md#limits).

### Independent disclosure replay and SDK interoperability

From the repository root, with the verified binary installed, run

```bash
python3 -B -m applications.forgetproof.research.disclosure_check applications/forgetproof/.build/forgetproof-verified
```

The [independent D1 oracle](research/disclosure_check.py) searches history backwards for each permission and quota and sums approved requests. It starts with both permissions granted and a quota of two, then enumerates four more events over eight choices. The verified binary agreed on all 4,096 histories, with 1,883 approvals and 2,213 denials across the histories. All 32,768 cuts agreed on decisions and final checkpoints. The checker memoizes identical native inputs, so cuts are comparisons rather than counts of distinct processes.

With the optional Python package mcp==1.30.0 in an isolated environment, run `python -B applications/forgetproof/research/sdk_check.py` from the root. The official SDK negotiated 2025-11-25 over stdio, listed exactly one tool, obtained ALLOW 4, disconnected and obtained DENY 6 on a fresh connection after the host cancelled delegation. The test used the verified binary. No network transport, external model or real disclosure was involved.

### Preview I/O confinement

The prior unconfined entry point was replaced with a checked panic-free contract. See [the proof map](PROOF_MAP.md) for exactly what it says. Both builds passed 31 tests. The published binary equaled the verdict. The compiler rejected a strict boundary mutation that preserved zero cents, an EOF-to-error change and a successful-write-to-failure change on the respective return goals. The early attempt to confine only the channel failed because unconfined callers cannot invoke a function with I/O clauses. Propagating the contract through every caller fixed that error.

## Session verdict

The session verdict milestone supersedes the earlier unconfined-entry assessment. Use [the proof map](PROOF_MAP.md) for trace semantics. No application axiom list is requested by the Bazel target, so the non-foreign verdict rule emits no extra axiom report. No proof-enabled source has an unconfined path. The execution-only Stage 0 adapters remain outside that claim.

| Artifact | SHA-256 |
|---|---|
| Bootstrap compiler | f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0 |
| Stage 0 program | 31a7993cc149cd1d91c547451953c301a1d1dc727b04761b34c2b14c4e63c4e4 |
| Native theorem | c86a2445adb3a06eeaa625cbb515520bba03c46fe7abe5a23cea71648a3f1615 |
| Executable and verdict | 83ce66ef7d7d68840407d7537874434e5a442600683f87b858865c54f242a1ce |

The execution suite passed all 24 named steps. Each mode passed 31 regression tests. Both AnTT kernels accepted 38 policy declarations, 110 research declarations and 43 translated obligations. [Six compiler controls](research/verdict_control.py) reject a strict exact-balance comparison, wrong W1 dispatch byte, inverted delimiter result, ALLOX, incorrect EOF and suppressed successful write. The independent Stage 0 mutation checks also passed. The host discarded partial results in regression tests.

Wire checks per mode with seed 24019 covered 1,751 headers, 90 replayed witnesses, 70 NONE results and 480 invalid W1 cases. Disclosure replay covered 32,768 cuts. G2 added 364 cuts per mode. Six authority and group tests passed. The official SDK and recorded local agent calls passed. Original replay, both local study rescoring runs, paired aggregate metrics and the long stream matched the deterministic baselines. The browser passed at 375 and 1280 pixels. A fresh extraction verified the source manifest and pinned binary and ran the shell demo. Timings in the initial reports are historical measurements. Repeat runs compare deterministic fields separately.
