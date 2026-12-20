# Ordered approval experiment

This separate Rattle executable has no monetary balance or clock. It simulates a single application whose owner selects a risk class. A trusted host maps four distinct principals to owner (0), reviewer (1), approver (2), executor (3). A command byte is 16 × role + action. Do not give the model raw input access. The simulator assumes the host has authenticated the command and checkpoint and serialized the stream. There is no connection to an external effect.

| Current checkpoint | Authorized command | Next checkpoint |
|---|---|---|
| 0 new | 1 low or 2 high submission by owner | 1 low or 2 high |
| 2 high | 19 review by reviewer | 3 reviewed |
| 1 low or 3 reviewed | 35 approve by approver | 4 ready |
| 4 ready | 52 finalize by executor | 5 complete |
| Any 0 through 4 | 5 withdraw by owner | 6 cancelled |

The first input byte is a checkpoint from 0 through 6. Each following byte gets one response. Its low nibble is the next checkpoint, bit 4 indicates an accepted transition. Every unlisted action is denied and retains state. Both terminal states reject everything. EOF after a checkpoint succeeds. Missing or malformed checkpoint returns 2. A transport failure returns 1. Discard every output on failure.

[AnTT specification](specs/Lib.antt) gives replay by induction over the continuation. The review, approve and execute lemmas characterize the required predecessor and role for each stage. The terminal lemma extends to every continuation. [The entry contract](proofs/Guarantee.antt) pins the trace relation including short or failed transfers in the modeled OS. This one-byte output reveals stage as well as permission. F1's lower bound does not apply to this observer.

After desktop verification run from the repository root:

```bash
(cd applications/forgetproof && .build/desktop/fp-bazel build --jobs=2 //workflow:workflow)
python3 -B -m applications.forgetproof.research.workflow_check
```

The independent role table checks 1,792 single transitions, 250 malformed starts and 627 restart cuts across 83 paths. For example, a high submission followed immediately by approval and execution produces two denials. Only after reviewer, approver and executor act in order can that item complete. An attacker who can forge a checkpoint of 4 could skip the prior approvals. This is a trust-boundary example, so the simulator must remain behind an authenticated host.
