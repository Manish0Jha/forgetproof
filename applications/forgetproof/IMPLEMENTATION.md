# Source map

Read the [protocol](PROTOCOL.md) and [proof map](PROOF_MAP.md) together. The trusted host authenticates the caller and supplies ordered events. The native session emits decisions and a final state. The host rejects any failed batch, even after an approval prefix.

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

## Additional components

* [Engine](engine.py) frames child processes. [Guard](guard.py) and [authority](authority.py) are distinct host-side recovery experiments.
* [Disclosure](native/src/disclosure.rt) and [shared budgets](native/src/group.rt) extend the native parser. The [workflow](workflow/README.md) has a separate byte protocol and executable.
* [Session oracle](research/session_oracle.py) decodes test streams independently. [Challenge](research/challenge.py) resums approved invoices for the paired study.
* The [local viewer](visual/server.py) runs native code. The [static site](../../docs/index.html) illustrates selected transitions in JavaScript.
