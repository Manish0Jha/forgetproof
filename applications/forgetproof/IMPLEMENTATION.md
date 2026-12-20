# ForgetProof · Implementation plan

> Historical record. Use [current instructions](README.md), [the acceptance table](PROGRESS.md) and [the verified trace contract](PROOF_MAP.md) for this preview.

[Proposal](README.md) · [Acceptance checks](AGENT.md) · [Protocol](PROTOCOL.md)

## Current repository structure

```text
applications/forgetproof/
├── native.sh                Build the model, reference program or proof-enabled targets
├── demo.sh                  Restart and corrupted-checkpoint demonstration
├── formal/
│   ├── src/lib.rt           Rattle purchase and one-event transition
│   ├── specs/Lib.antt       Contracts, account model and restart theorem
│   ├── proofs/Lib.antt      Rattle default tactic
│   └── antt-project.json    Standalone model check
├── native/
│   ├── src/main.rt          Rattle parser, streaming fold and serializer
│   ├── src/probes.rt        Generate distinguishing requests for two saved states
│   ├── channel/             Standard I/O adapter for the proof-enabled build
│   ├── reference/           Minimal language items and Linux I/O for stage 0
│   └── check.py             Black-box process and restart tests
├── fixtures/                Equivalent JSON and native input examples
├── tests/                   Python reference tests
├── events.py                Validated Python events
├── compact.py               Python state fold and JSON snapshots
├── compare.py               Full replay and shortest counterexample search
├── __main__.py              Python demonstration
└── RESULTS.md               Evidence, limitations and remaining work
```

## Input and output contract

`compact(events)` returns `policy_version`, `last_sequence`, `limit_cents`, `spent_cents` and `auto_enabled`. `step(state, event)` returns a decision and new state. `distinguish(history, snapshot, alphabet, depth)` returns a shortest decision mismatch or a search bound.

## M1 · Executable reference and independent checks

1. Define initially disabled purchasing, explicit grants and revocations, absolute limit changes and positive purchase requests. The demo’s first grant enables purchasing. A limit edit alone never reenables it. Reject duplicate or missing sequence numbers.
2. Keep full history replay independent of the incremental transition function. Require sufficient unspent funds and permission. Denied purchases do not consume funds. Preserve actual spent totals even when a limit is reduced below them.
3. Compact every prefix, reload a versioned snapshot and replay the remainder. Explore future events breadth-first on small amounts. Compare both decisions and relevant successor state. Order event IDs deterministically.
4. Test a summary missing authorization and a second one that retains only remaining funds. Show why the latter fails after a limit change. Track the size of the snapshot versus original serialized events.

## M2 · Rattle and AnTT

The native reference build runs. See [RESULTS.md](RESULTS.md) for checked statements and the remaining proof obligations. The original milestone follows.

Implement the fold and one-event update in Rattle. Define a relation between replay histories and summaries in AnTT. Prove the empty state and preservation by every valid event, then induct on an arbitrary future suffix to obtain identical decisions. Check serialization separately. A finite-depth comparison only supports a bounded claim.

Follow the [proof and build instructions](desktop/README.md). Keep the reference and checker separate. Record which paths actually run the Rattle code and which remain in the reference model.

## Evaluation

Report snapshot bytes, replay decisions compared, shortest failing continuations and tested depth. Measure actual compression on long histories without assuming a fixed percentage.
