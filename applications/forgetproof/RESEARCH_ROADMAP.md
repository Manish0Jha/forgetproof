# Research roadmap

The observable is the sequence of approval decisions for legal future requests within one fixed policy and scope. A checkpoint need not reconstruct earlier events. Retention of audit evidence and deletion from backups are separate requirements.

| Phase | Evidence needed for completion |
|---|---|
| P0 | Fresh reference and negative controls, equal bootstrap stages 4 and 5, cat smoke test, proof-enabled policy and native targets, behavioral suite on that binary. Inspect verdict scope. |
| P1 | Connect canonical encoding and parsing to replay. Bound legal suffix length by remaining cursor space. Exercise truncation, overflow, failed writes and recovery at every cut. Identify the exact formal boundary. |
| P2 | Model independent consent and delegation. Reject cross-scope substitution and stale edits. Test rollback of the local store against a separately protected latest head, including interrupted updates. |
| P3 | Test a local stdio MCP client and server. Agents can request synthetic decisions only within a host-selected scope. Keep keys, enrollment and edits outside tool arguments. |
| P4 | Let a user change a synthetic future and compare decisions from replay, checkpoint and lossy memories. Show a replayable distinguishing suffix. |
| P5 | Publish no data. Check in deterministic workloads, independent evaluation, adversarial cases, raw aggregate metrics, reproduction commands, assumptions and a paper draft. |

A failed control must fail for its intended reason. Treat missing prerequisites and timeouts as inconclusive. Keep executable results separate by compiler mode.

## v0.1.0 scope

The original study used a single workstation with 47 GiB available to WSL2. Run a fresh pinned clone with isolated dependencies, home, caches and its own source bootstrap. Serialize large builds, preserve successful artifacts and compare verdicts, hashes and execution. Test a separate local authority identity and deny application access to its storage. Shared administrator and hardware failure remain risks. Defer physical independence and third-party review to future validation.

## v0.2.0 closing milestone

This milestone closed after a clean checkout check and local source kit verification. The [final experiment](research/FINAL_RESULTS.md), [minimum decision memory](research/MINIMALITY.md), [ordered workflow](workflow/README.md) and [internal review](research/REVIEW.md) complete the internal research agenda. Independent review, alternative inference configurations and new policies remain open research questions.
