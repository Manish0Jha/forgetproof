# ForgetProof · v0.2.0 · Open Research Release

The [final results](research/FINAL_RESULTS.md) compare exact checkpoints, recent history, balance summaries and two local models. Start with the [paper](research/PAPER.md) for the claim, [internal review](research/REVIEW.md) for counterexamples and [operations guide](OPERATIONS.md) for reproduction. The frozen scope covers synthetic evaluation only.

Can a policy keep making the same decisions after its history leaves the decision process? In this synthetic example, a balance of $2,000 hides a revoked permission. A checkpoint also retains the permission, cumulative spend, absolute cap and event cursor. The next $1 request is denied.

## Quick start

For the Python quick start, see the [root guide](../../README.md). For the full build on x86-64 Ubuntu, run `./tools/fetch-rattle.sh` from the repository root first. The [desktop guide](desktop/README.md) covers checkout and prerequisites. Use a trusted checkout and private caches. On first installation run setup and build in that order. Preserve an existing matching compiler.

```bash
a=applications/forgetproof
fp="$a/desktop/rattle-wsl.sh"
"$fp" check
# First installation only
"$fp" setup
"$fp" build
# Proof-enabled application and smoke test
"$fp" verify
"$a/demo.sh" "$a/.build/forgetproof-verified"
python3 -B -m applications.forgetproof.visual.server
```

Open http://127.0.0.1:8765 and stop with Ctrl+C. [Three-minute walkthrough](DEMO.md). For a quick execution-only comparison use `"$fp" reference` followed by `"$a/demo.sh"`. Stage 0 provides no native contract verdict.

## What is covered

[Proof map](PROOF_MAP.md) · [Progress and open gates](PROGRESS.md) · [Wire protocol](PROTOCOL.md) · [Benchmarks](BENCHMARKS.md) · [Paper](research/PAPER.md) · [Review checklist](research/REVIEW.md)

```text
synthetic user → trusted host → scope, edits, clock, membership
local model → bounded MCP arguments → host checks → Rattle process
                                      ↕                  ↓
                           protected head ← validated complete batch
                                      ↓
                           synthetic decision / retry receipt

test prefix → independent replay oracle → comparison only
```

F1 covers purchases, W1 probes F1 pairs, D1 simulates record counts and G2 shares a budget across two accounts. The [MCP adapter](AGENT_DEMO.md) uses D1 and a local protected-head assumption. The separately permissioned [authority](AUTHORITY.md) is an additional host integration. The visual comparator intentionally retains synthetic prefixes outside the checkpoint process. Read the [operating guide](OPERATIONS.md) before interpreting results. This release provides no production access, erasure or compliance assurance.
