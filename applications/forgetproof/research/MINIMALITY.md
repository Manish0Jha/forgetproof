# The minimum F1 decision memory

Fix a cursor i and a common maximum M for amounts and cursor. Histories can be compared if they are in the same fixed scope. Write h = M − i, p for spending, r = max(cap − p, 0), a = r if enabled and 0 otherwise, and q = p if enabled and M otherwise. Observe only future decisions under legal continuations. Exact checkpoint bytes, output fields, elapsed time and audit queries are outside this observation.

## Checked characterization

[necessary, minimal and finite_none](theory/src/Lib.antt) give both directions. With no remaining events every account is equivalent. With one, equality of a is necessary and sufficient. With two, equality of (a,r,q) is required. With at least three, equality of (a,r,q,p) is required. The checked Quiet predicate encodes these equalities as zero gaps under the corresponding cursor conditions.

A purchase one above the smaller capacity distinguishes unequal capacities. Regrant exposes unmasked room. A cap edit to one above the smaller effective spend, then a one-cent purchase, tests effective spend. A prior grant exposes actual spend. In each test a nonzero gap supplies an amount within range. The converse uses closure under transitions. For any exact deterministic store, equality of stored values must imply these tests cannot distinguish the accounts. The lower bound applies to a memory used without a second hidden information source.

## Counting argument (mathematical derivation, tested separately)

For each p from 0 through M, r ranges from 0 through M−p. There are T=(M+1)(M+2)/2 pairs. At horizon two, enabled states give T distinct triples. Disabled states add one per r except r=0, which collides with enabled p=M. At horizon three or more, both permissions give T classes each, with one overlap at p=M and r=0. In particular the permission bit is sometimes redundant. Distinct caps below historical spending can also merge. A canonical representative can set cap=p+r.

| Remaining events | Classes | Minimum fixed bits at M=2^64−1 |
|---|---:|---:|
| 0 | 1 | 0 |
| 1 | M+1 | 64 |
| 2 | T+M | 128 |
| ≥3 | 2T−1 | 129 |

A fixed-width code with b bits has at most 2^b values. Ranking the classes attains the ceiling of log2 of the class count. These counts cover all bounded inputs. For reachable prefixes they are tight when i≥5. To realize a positive spend, grant, set cap to p, buy p, set the desired cap and optionally revoke. For p=0 omit the purchase. Pad with revocations at the beginning to reach the fixed cursor. At earlier cursors reachable subsets may be smaller. At cursor zero the canonical initial state requires no policy bits.

[quotient.py](quotient.py) ranks the triangular rows and decodes representatives. For horizon two, a disabled positive r uses the additional r slot. For ≥3, disabled states use a second triangle excluding the common zero code. This is a decision-only representation. Do not put the representative back into an authenticated ledger as if it were the historical account. The benchmark includes cursor bytes and exact-field storage, so a small sampled varint checkpoint does not contradict a worst-case lower bound.

Run `python3 -B -m applications.forgetproof.research.quotient`. Independently refining all transitions for M=0 through 32 and horizons 0 through 4 matched the partitions and counts. Seed 31415 plus endpoint checks gave 40,008 rank round trips at the u64 bound. The general class counts and Python implementation have not been kernel-verified. No claim extends to variable-length average size, arbitrary policies, D1, G2 or external storage.
