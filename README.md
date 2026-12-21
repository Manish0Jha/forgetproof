# ForgetProof

**Verified policy memory for AI agents** · v0.2.0 · Open Research Release

**What can an AI agent safely forget?** ForgetProof studies which facts a policy must retain to make the same decisions after restart as it would with full history.

An AI purchasing agent spends $3,000 of a $5,000 budget. The owner revokes permission. After a restart the agent still has $2,000 left. **Should it be allowed to spend $1?**

ForgetProof denies the purchase. It keeps the revocation in a compact checkpoint. Given two valid purchasing checkpoints at the same event position, ForgetProof can construct a sequence of up to three events that exposes a difference in future decisions, or report that no legal continuation can distinguish them.

[Browser simulation](docs/index.html) · [HTML documentation](docs/guide/index.html) · [Quick start](#try-it-in-one-minute) · [Build with Rattle](BUILD.md) · [Paper](applications/forgetproof/research/PAPER.md) · [Experiments](applications/forgetproof/research/FINAL_RESULTS.md) · [Proof map](applications/forgetproof/PROOF_MAP.md) · [Coding agents](AGENTS.md)

## Use and support

ForgetProof is provided **as is, without warranty**, subject to applicable law and any written agreement. You are responsible for evaluating its suitability and the risks of using or redistributing it. Use synthetic data for evaluation. The proofs cover specific models and assumptions. They do not certify a deployment.

**Owner-maintained repository.** You can download, fork and reproduce this release. Only the owner publishes updates. The issue tracker is disabled and external pull requests are closed. This release includes no commitment to provide support, maintenance, fixes or a response by a particular date. See [Apache License 2.0](LICENSE), sections 7–9, for the warranty and liability terms. Follow [SECURITY.md](SECURITY.md) for handling sensitive findings.

## Try it in one minute

With Python 3.11 or newer, run these commands. No compiler, model, API key or package installation is needed.

```bash
git clone https://github.com/Manish0Jha/forgetproof.git
cd forgetproof
python3 quickstart.py
```

On Windows, use `py -3.12 quickstart.py` in PowerShell. The walkthrough runs a Python model, checks a restart in a separate process and runs the unit tests. Look for the saved checkpoint and a final PASS.

```text
Saved F1 5 500000 300000 0
After restart: DENY 6  /  DENY 8  /  ALLOW 10  /  DENY 11  /  F1 11 600000 600000 1
```

The checkpoint remembers the position, cap, cumulative spending and permission bit. The first two purchases fail even after a limit increase. The owner explicitly grants permission again. A $3,000 purchase succeeds and the next cent exceeds the cap.

**Using a coding assistant?** Give it this prompt.

> Read AGENTS.md and BUILD.md. Run the offline quick start and explain the four decisions. Report the checks that passed and which checks need Rattle. Leave my machine settings and repository visibility unchanged.

For the full offline check run `python3 tools/validate.py --public`. It reconstructs the deterministic comparisons with Python and checks the recorded model arithmetic. Use `python3 quickstart.py --doctor` for local prerequisites. On macOS the same Python commands are expected to work but remain untested. The native path targets Ubuntu x86-64 with AVX2.

## How it works

![Five events, one saved checkpoint, and a denied purchase after restart](docs/trace.svg)

The host authenticates the caller and supplies the current state. The Rattle program checks the stream and emits decisions and a final checkpoint. The caller must discard an entire failed batch. The separate full-history replay is an evaluation reference.

A new question can require information you discarded. For example, granting permission and then revoking it can end in the same state as revoking twice. Both histories imply the same future purchases. Only one tells you permission was once granted.

## Choose a path

| Goal | Where to start |
|---|---|
| Try a scenario in a browser | Open `docs/index.html` locally for the interactive JavaScript simulation |
| Use a real Rattle executable | [Compiler setup, verdict check and demo](BUILD.md#native-build) |
| Understand the guarantee | [When are two histories interchangeable?](applications/forgetproof/research/MINIMALITY.md) |
| Review the data | [Final tables](applications/forgetproof/research/FINAL_RESULTS.md) and [aggregate JSON](applications/forgetproof/research/validation_results.json) |
| Explore tool use and recovery | [MCP experiment](applications/forgetproof/AGENT_DEMO.md) and [separate authority](applications/forgetproof/AUTHORITY.md) |
| Study multi-person approval | [Ordered workflow](applications/forgetproof/workflow/README.md) |
| Assess fit | [Lab brief](applications/forgetproof/research/LAB.md) and [enterprise brief](applications/forgetproof/research/ENTERPRISE.md) |

## What the study found

The original study generated 1,024 synthetic purchase histories with eight future requests each. At a 32-byte ceiling the native checkpoint matched full replay on all **8,192 decisions**. A variable-length exact encoding matched every decision at 16 bytes. At that smaller budget the native text format fit 888 histories out of 1,024.

The central result is a checked criterion for when two bounded purchasing states preserve the same future decisions at a shared event position. The numerical worst-case memory bound is derived separately. [Read the evidence and limits](applications/forgetproof/PROGRESS.md).

## Enterprise evaluation and trust boundary

Try [withdrawal and recovery](applications/forgetproof/AGENT_DEMO.md#withdrawal-across-recovery) with a synthetic disclosure tool. The agent proposes a count. A trusted host fixes the scope, enforces consent and rejects stale state. A historical receipt cannot authorize a second effect. A [shared budget](applications/forgetproof/PROTOCOL.md#g2-shared-usd-budget) separately models two members with expiring permissions.

The proof-enabled program checks the modeled session on normal return. The host still needs to discard partial output, prevent rollback and coordinate any external effect. See the [source map](applications/forgetproof/IMPLEMENTATION.md).

## Limitations

Use fictional transactions. The proofs assume the stated event grammar, policy and modeled calls. The host, identity, protected storage, clock and operational controls remain trusted. This work provides no physical deletion, compliance, general agent safety or production authorization guarantee. Independent review and reproduction on unrelated hardware remain open.

## Repository layout

- [Application](applications/forgetproof/) includes the Python model, native Rattle implementation, AnTT proofs, tests, local viewer, research and build tooling.
- [Website](docs/) contains the static browser experience. See [publishing instructions](PAGES.md).
- [Build guide](BUILD.md) covers the standalone dependency setup and optional local study. Study results predate this standalone packaging.
- [Tools](tools/) fetch the [pinned public Rattle sources](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56) for native builds. Compilers, credentials, raw model journals and executables are excluded.

Independent research built with Rattle and AnTT. No affiliation with or endorsement by Anthropic is implied. See [LICENSE](LICENSE) and [NOTICE](NOTICE) for licensing and upstream attribution.

## Reproduce and cite

See [checks for independent work](CONTRIBUTING.md), [security guidance](SECURITY.md), [dependencies](DEPENDENCIES.md) and the [release checklist](RELEASE_READINESS.md). Cite [the software](CITATION.cff) with the commit, compiler mode and experiment you evaluated.

**Manish Ojha** · [Download the working paper](docs/forgetproof.pdf) · [LaTeX source](paper/main.tex) · [BibTeX](docs/forgetproof.bib) · [Reproduction guide](docs/reproduce.txt) · [Standalone validation record](RELEASE_READINESS.md#standalone-validation-record)

Try a different machine or find two histories that challenge a stated equivalence. Include the observer, smallest synthetic input and exact revision in your own reproduction notes.
