# ForgetProof · Original acceptance criteria

> Historical record. Use [current instructions](README.md), [the acceptance table](PROGRESS.md) and [the verified trace contract](PROOF_MAP.md) for this preview.

## Assignment

Build an event compactor and replay oracle for a purchase policy. Show a minimal distinguishing future request for a faulty summary and prove preservation for the correct update rules.

See the [implementation plan](IMPLEMENTATION.md), [protocol](PROTOCOL.md) and [contributor instructions](../../AGENTS.md). The checklist below records the original design. See [validation status](PROGRESS.md) for the completed work.

## Acceptance checks

- [ ] The demo retains 200,000 cents of headroom and denies a 100-cent automatic purchase.
- [ ] The broken summary that reenables purchasing has a one-request distinguishing continuation.
- [ ] A new limit leaves revocation intact. An explicit regrant allows a purchase exactly at the remaining limit.
- [ ] Reject a repeated event, a gap, a negative purchase and an unknown snapshot version.
- [ ] Compare uninterrupted replay with compaction at every boundary on generated small histories. Test lowering and restoring limits.
- [ ] Show a shortest counterexample for the spend-history defect. Check all shorter continuations on a small alphabet.

## Reproduce from the repository root

```sh
python3 -B -m applications.forgetproof demo
python3 -B -m applications.forgetproof demo --json
python3 -B -m unittest discover -s applications/forgetproof/tests -p 'test_*.py'
```

## Evidence

The [proof map](PROOF_MAP.md) and [evaluation](research/FINAL_RESULTS.md) describe the implemented milestones and remaining limits.
