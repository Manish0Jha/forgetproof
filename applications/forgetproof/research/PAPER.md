# ForgetProof: Exact Memory Bounds and Three-Event Distinguishability for Revocable Spending Policies

Manish Ojha · Independent Researcher · December 2026 · Open Research Release v0.2.0

## Abstract

When can a purchasing agent discard its history without changing any future authorization decision? We study a deterministic policy with revocable permission, an editable absolute spending cap and cumulative charges. For any two valid states at the same event position, if any legal continuation distinguishes them, a sequence of at most three events does. Some pairs require all three. Machine-checked proofs establish the decision equivalence criterion at each remaining horizon. A separate counting argument gives tight worst-case fixed widths of 0, 64, 128 and 129 bits at horizons zero, one, two and at least three for the full bounded 64-bit account domain with a known cursor. On 1,024 synthetic histories a textual checkpoint matched all 8,192 replay decisions within 32 bytes. Variable-length integers fit all histories within 16 bytes, but only 45 after rescaling amounts toward the 64-bit limit. These storage measurements depend on the workload. The three-event bound depends on the policy.

## Introduction

An owner authorizes a purchasing agent to spend $5,000. The agent spends $3,000. The owner revokes permission, and the service restarts. A summary that records only the $2,000 balance gives the right arithmetic and no answer to the authorization question. A service that assumes permission by default will approve a forbidden dollar.

Keeping a permission bit resolves this example. It still leaves a second ambiguity. Suppose two accounts are disabled, each with $2,000 remaining. One has spent $3,000 against a $5,000 limit, the other $1,000 against $3,000. Grant permission, replace the limit with $3,500 and request $501. The first account denies the request and the second allows it. No shorter experiment can separate this pair. The reason is that an absolute limit edit preserves past spending.

The relevant observation is the sequence of future purchase decisions. The host may still need invoices for disputes, compliance or audit. We study only the state required by a deterministic policy evaluator at a trusted restart point.

### Research questions

Which account differences can a legal future expose? How many fixed bits does any exact deterministic store require? When do errors in restored fields change decisions on a controlled workload?

### Contribution

Three events suffice to distinguish any separable pair at a common cursor, and some pairs require all three. Under revocable delegation, ResidualAuth [1] distinguishes histories by future command validity. Here two accounts can agree on permission and remaining room yet respond differently to a new cap. We characterize that difference for every remaining horizon, construct a shortest separating test when one exists, and count the resulting classes separately. Describing exact state through classes of histories that no future can distinguish is their framing and a classical one. Our result is a closed form for one budgeted policy.

## Relationship to prior work

### Residual authorization

ResidualAuth [1] compares histories by the validity of future grants, revocations and uses. Redundant delegation paths can produce different residual states even when current reachability agrees. The authors derive storage bounds and separate the maintenance of authorization state from an agent’s ability to use it. Our purchasing policy (F1) has one permission bit and no delegation graph. It emits decisions even for denied purchases, which consume a position and permit further requests. The source of ambiguity in F1 is the interaction between a replaceable cap and an irreversible running total. That structure yields a three-event upper bound on witness length and an exact partition at the last two cursor positions. Neither bound transfers automatically to a graph of delegations.

The closest lower-bound argument is Proposition 3 of ResidualAuth [1]. The shared argument rules out merging distinguishable states. To obtain an upper bound as well, we show that four threshold tests exhaust the observable differences and construct a representative for each class.

| Aspect | ResidualAuth, Proposition 3 | ForgetProof, Theorem 1 |
| --- | --- | --- |
| Observation | Success or failure of each command | Purchase decisions only |
| Rejection | Live state unchanged | Cursor advances, spending unchanged |
| Conclusion | Distinct continuation languages force distinct monitor states | Necessary and sufficient key at each horizon, with a tight three-event bound |

### Distinguishability and prediction

Moore’s experiments distinguish sequential machines through their outputs [2]. Hopcroft’s partition refinement minimizes finite automata [3]. With a common cursor, the remaining number of inputs is fixed. We exploit the order of integer thresholds to derive the partition without enumerating the 64-bit state space. Predictive representations describe states through future tests [4], and causal states group histories by conditional laws of future observations [5]. State abstraction in decision processes depends on the quantity an abstraction must preserve [6]. Here the test is exact equality of deterministic outputs for every allowed intervention. A distribution over future actions is unnecessary.

### Monitors, snapshots and freshness

Execution-history access control [7] and security automata [8] motivate a policy monitor outside the acting program. Finite-trace monitors reason about the possible continuations of an observed prefix [9]. Our observer compares a stream of decisions rather than a single verdict about a temporal formula. Event sourcing allows reconstruction from a retained log [10]. A decision-only checkpoint can sacrifice that ability. Zanzibar [11] addresses causal consistency across authorization changes in a distributed service. We assume a host that supplies the latest authentic state and serializes events for one scope. Correct decoding alone cannot establish freshness.

Moore equivalence of order h compares acceptance for words up to length h [24] (Section 4). We compare decision streams and show that the partition stabilizes by depth three for this particular transition system. Operational spending controls can aggregate charges over time intervals with delays [25]. Our cap edits act immediately on a single cumulative total. Window expiration and delayed charges would require a new analysis.

### Memory in language agents

MemGPT manages access to information across memory tiers [12]. LongMemEval includes knowledge updates in conversational memory evaluation [13], and Fan et al. [14] examine tracking of changing state. Shen et al. [15] study whether revoked facts remain available at retrieval. Cerruti et al. [16] examine how stored records can create apparent authority. These are distinct failure points. Our experiment supplies the prefix directly, restores one account and passes it to a fixed executor. It tests the summary, without testing retrieval or asking a model to choose an action. Tool attacks such as those evaluated in AgentDojo [17] require separate tests. Discarding an event prefix also leaves trained weights unchanged, outside the objective of machine unlearning [18].

## Model and claim

Fix an integer bound `M ≥ 1`. The implementation uses `M=2⁶⁴-1` for both amounts and the event cursor. A state `s=(c,p,b)` consists of an absolute cap and cumulative approved spend in `{0,…,M}` cents, and a permission bit. Initially `s=(0,0,0)` and the cursor `i=0`. After position `i`, at most `h=M-i` events remain. Every valid event advances the cursor exactly once, including a denied request. Cursor wrap is forbidden. Events carry consecutive positions, suppressed below.

Grant `G` and revoke `R` set `b` to one and zero. An edit `L(y)` sets `c=y` for `0 ≤ y ≤ M`, even below past spend. For `1 ≤ x ≤ M`, purchase `B(x)` emits an approval precisely when

> b=1  and  p+x ≤ c. (1)

Only approval adds `x` to `p`. Equation (1) uses natural arithmetic. An implementation can check `x ≤ max(c-p,0)` with guarded subtraction. Other events emit no purchase decision. Legality depends on syntax, range and position, so the two accounts admit the same continuations.

**Definition 1** (Decision equivalence). At a fixed cursor and scope, write `s ≈ₕ t` when every legal continuation `u` of length at most `h` produces the same ordered purchase decisions from `s` and `t`. Compare histories through their reached states. The observer sees neither checkpoint bytes nor audit information.

Define available room `r`, immediate capacity `a`, and effective spend `q` by

> r=max(c-p,0),   a=br,   q=bp+(1-b)M. (2)

Replacing the limit with `y` gives immediate capacity `max(y-q,0)`. A disabled account therefore behaves under a limit edit like an enabled account that has already spent `M`.

**Theorem 1** (Bounded purchasing equivalence). *For any two bounded accounts at a common cursor, `s ≈ₕ t` holds if and only if the entries in the corresponding row agree.*

| Remaining events | Required key |
|---|---|
| 0 | Empty |
| 1 | a |
| 2 | (a, r, q) |
| 3 or more | (a, r, q, p) |

*For unequal keys there is a distinguishing continuation of length at most `min(h,3)`.*

*Proof.* For necessity take the first unequal quantity in the order `a,r,q,p` present in the key. Let `d` be the smaller of its two values. The following tests are executable because `d<M` whenever the values differ.

| Gap | Continuation        | Reason for disagreement                |
|:---:|:--------------------|:---------------------------------------|
| `a` | `B(d+1)`            | Only the larger capacity suffices.     |
| `r` | `G, B(d+1)`        | Grant makes room spendable.            |
| `q` | `L(d+1), B(1)`     | Only the smaller effective spend fits. |
| `p` | `G, L(d+1), B(1)` | Grant exposes actual spending.         |

The key includes each quantity only when its test fits. For the last two tests the account with the smaller spend has one cent of capacity after the edit and the other has zero.

For sufficiency the empty suffix is immediate. With one event, `a` determines every possible output. With two, compare capacity after the first event. Grant gives `r`, revocation gives zero, and an edit gives `max(y-q,0)`. A denial leaves `a` unchanged. An approval occurs on both sides and leaves `a-x`. Thus the second decision also agrees.

For longer horizons, equality of the full key is invariant. Equal `p<M` and equal `q` imply equal permission. On a grant or revocation the two accounts retain equal room and spend. On a cap edit, equal spending gives equal new room. On an approval both spends increase by the same amount and both rooms decrease by it. A denial changes neither account. If `p=M`, permission can differ, but both accounts stay at zero room forever. In every case immediate outputs agree and the successor keys agree. Induction on suffix length finishes the proof. □

The two disabled accounts in the introduction have equal `a=0`, equal `r` and equal `q=M`, but different `p`. Theorem 1 rules out a shorter witness. The test above uses a one-cent gap. The $501 example uses the same ordering with a larger threshold.

**Corollary 1** (Safe collisions). *If a deterministic summary with no hidden per-history information answers every legal continuation exactly, accounts mapped to the same stored value must have equal `Kₕ`.*

*Proof.* The same stored value and continuation give the same answer. A differing key would supply a continuation contradicting exactness. □

## Counting decision classes

The following derivation is separate from the machine-checked equivalence proof. It treats the cursor as known and allows every bounded account, including caps below spending.

**Proposition 1** (Fixed-width decision memory). *Let `T=(M+1)(M+2)/2`. The number `Nₕ` of equivalence classes and the minimum width for the 64-bit domain are*

| *Horizon*    |  *`Nₕ`* | *`⌈log₂ Nₕ⌉` for `M=2⁶⁴-1`* |
|:-------------|---------:|--------------------------------------------:|
| *0*          |    *`1`* |                                    *0 bits* |
| *1*          |  *`M+1`* |                                   *64 bits* |
| *2*          |  *`T+M`* |                                  *128 bits* |
| *At least 3* | *`2T-1`* |                                  *129 bits* |

*Proof.* At one event every capacity from zero to `M` is possible. At two events enabled accounts give one key for each `(p,r)` with `0 ≤ r ≤ M-p`. Summing the row sizes gives `T`. Disabled accounts give `(0,r,M)`. Only the zero-room case overlaps an enabled account, at `p=M`. Thus they add `M` classes. At three or more events each permission value gives a triangle of `T` keys, with just the common `p=M,r=0` key shared.

The collision bound requires at least `⌈log₂ Nₕ⌉` bits. Conversely enumerate the keys, store the index, and decode a representative for subsequent decisions. Order rows by `j=M-p` starting at zero. Row `j` has `j+1` entries, so the rank is `j(j+1)/2+r`. The shared point has rank zero. For two slots append disabled positive rooms in order. For longer horizons append the disabled triangle omitting the shared point. A representative can take `c=p+r`. At one slot choose an enabled state with cap `a` and zero spend. Reading a representative and re-encoding after each event remains exact because equality for all continuations implies equality of residual outputs after the first event. Finally `2T-1=2¹²⁸+2⁶⁴-1` for the implemented bound, strictly above the capacity of 128 bits. □

### Reachability

For a fixed `i ≥ 5` every required representative is reachable. Grant, set a cap of `p`, buy `p` if positive, edit to the desired cap and revoke if required. Pad at the beginning with revocations. Earlier cursors can admit fewer states. At cursor zero the wire format admits only the initial account. No fixed-width claim here counts cursor storage, provenance, authentication, retry records or audit history.

## From decision equivalence to a running program

### Exact restart

The F1 checkpoint stores the actual cursor, cap, spending and permission. For example, `F1 5 500000 300000 0` followed by a line feed encodes the first scenario. From there `B(100),L(600000),B(100),G,B(300000),B(1)` yields deny, deny, allow, deny. A limit increase alone cannot cancel a revocation.

For a legal prefix `H` and continuation `U` with `|H|+|U| ≤ M`, folding over `HU` equals folding over `U` from the state after `H`. A successful addition never exceeds the current cap, so field bounds hold inductively. The modeled decimal codec round-trips the bounded fields. Composing these facts gives equality of the final account and suffix outputs after restart, a stronger guarantee than the decision-only equivalence used for counting.

### What was checked

In the AnTT development, `Quiet` requires zero gaps at the applicable horizons. The results `finite_none` and `necessary` give the two directions of Theorem 1, and `minimal` gives the collision implication. The stream model includes deterministic update codes, which agree on common inputs. Only purchases produce decision lines. Restart uses `reachable_restart` and `serialized_restart`. Two proof kernels checked the mathematical development. Proposition 1 and the Python ranking implementation were evaluated separately. Independent transition refinement agreed for bounds 0 through 32 and horizons 0 through 4. The Python ranking implementation at the 64-bit bound passed 40,008 rank round trips including boundary cases.

| Claim | Evidence | Scope |
| --- | --- | --- |
| Theorem 1, sufficiency | finite_none | Equal decisions within the horizon |
| Theorem 1, necessity | necessary | Agreement implies the key conditions |
| Corollary 1 | minimal | Safe collisions of exact summaries |
| Proposition 1 | Counting argument | Widths derived separately |

### Native boundary

The W1 operation consumes two equal-cursor F1 records and returns the first feasible distinguishing probe in the order of the proof, or `NONE`. Rattle [19] checks a contract on the modeled exchange trace. The proof-enabled entry confines calls to single-byte input and output. On normal return a session must satisfy the parsing, transition, announcement and termination relation. Syntax and ordering failures return status 2 and transport failures status 1. An approval printed before a later failure must be discarded with the entire batch.

As in verified compilation [20], the specification and its connection to execution matter. The byte-list codec and operational parser proofs use distinct interfaces. We do not claim a single proof from arbitrary operating system bytes to economic effects. Partial correctness supplies no time bound. We trust the compiler front end, extraction, kernels, modeled calls and host binding. We compared the proof-enabled purchase and workflow executable bytes with their respective verdicts. Six deliberate semantic mutations were rejected. A separate decoder agreed on 4,316 synthetic sessions per mode (seed 40813), including invalid inputs and failed-batch prefixes.

## Closing study

### Paired design

Our primary comparison follows a fixed protocol and generator [21]. For each seed from 40000 to 41023, Python 3.12 generates a prefix of length 16, 32, 64 or 128, cycling in order. All 1,024 prefixes were distinct. Each starts with a grant and a cap of 100 cents. Subsequent events are grants, revocations, cap changes or requests with probabilities 0.1, 0.1, 0.2 and 0.6. Caps are uniform integers from 0 to 200 and purchases from 1 to 200. These small amounts favor short integer encodings.

The full-history comparator sums a list of approved charges. With `p` the reference spend at the split, every candidate receives the same diagnostic suffix

> B(1), G, B(1), L(p+2), B(1), B(2).

If `k` of these four requests succeed on replay, append a grant and a limit of 500, then `4-k` one-cent requests, a revocation and `k` one-cent requests. This gives four reference approvals and four denials per history. The compressor sees the prefix alone. All representations of a given prefix face the same suffix. Its dependence on reference spend and outcomes makes this a sensitivity test. It cannot estimate deployment error rates.

### Storage and scoring

We compare ceilings of 16, 32, 64, 128, 256 and 512 bytes. F1 uses ASCII including its newline. Fixed binary uses three 64-bit integers and one byte. Varints use unsigned variable-length integers and the permission byte. Full replay stores unnumbered lines, raw or compressed with zlib level 9. Recent history keeps the longest complete trailing lines that fit and replays them from zero. The balance baseline treats room as a new cap, sets spending to zero and preserves permission. It differs from the illustrative failure that forgets revocation. Truncated histories, balances and model responses include the cursor. Code and method identity are shared constants. No additional per-history state is available to the predictor.

Over-budget and malformed records abstain. We report coverage and error conditional on coverage. Each distinct restored state is evaluated by the same policy in each compiler mode and checked against separate replay. Both modes agreed on the aggregates. The 80 model histories are a subset of the 1,024, so we compare them to controls on that subset.

| Representation       |      16 B |      32 B |     128 B |     512 B |
|:---------------------|----------:|----------:|----------:|----------:|
| F1 text              |   888/888 | 1024/1024 | 1024/1024 | 1024/1024 |
| Varint               | 1024/1024 | 1024/1024 | 1024/1024 | 1024/1024 |
| Fixed                |         — | 1024/1024 | 1024/1024 | 1024/1024 |
| Full history         |         — |         — |   256/256 |   768/768 |
| Compressed           |         — |         — |   512/512 | 1024/1024 |
| Recent               |   29/1024 |   64/1024 |  355/1024 |  810/1024 |
| Balance + permission |   43/1024 |   43/1024 |   43/1024 |   43/1024 |

**Table 1.** Histories with eight correct decisions / covered histories, out of 1,024 attempts per column. A dash indicates zero coverage.

### Exactness, coverage and cost

Table 1 shows selected ceilings. At 32 bytes all three exact checkpoint encodings matched 8,192 decisions. At 16 bytes F1 abstained on 136 histories, whereas varints covered all histories. Mean sizes were 15.29 bytes for F1 and 5.09 for varints. A variable-length code can be short on small inputs and long elsewhere. The sample includes cursor bytes, whereas Proposition 1 treats the cursor as given. The theorem supplies no compression advantage to a particular serializer.

At 512 bytes the balance method reconstructed the wrong fields on 982 histories but disagreed on decisions on 981. All 1,193 errors were false approvals. Recent history restored 229 wrong states and diverged on 214 histories, with 195 false approvals and 73 false denials. A wrong state may escape a finite set of probes. Conversely, one erroneous charge can affect later answers. We resample whole histories for conditional 95% percentile intervals on excess decision error relative to exact replay (2,000 draws, seed 1701). The balance estimate was 14.56% \[14.21, 14.93\] and recent history 3.27% \[2.82, 3.72\]. These intervals describe the constructed sample under resampling.

### Model-written summaries

For seeds 40000 through 40079, two local models each received one attempt to output cap, spend and permission in canonical comma-separated decimal form. We used llama-cpp-python 0.3.18 on CPU, a 4,096-token context, temperature zero, seed 1701 and a 32-token output limit. Qwen2.5-7B-Instruct [22] used ChatML. GPT-OSS-20B [23] used direct final output with low reasoning. Stored bytes include the unmodified UTF-8 completion and cursor. We neither retried nor repaired malformed answers. Models summarized the prefix. They did not make purchase decisions.

| Method               | Valid |  FA |  FD |  Errors | Rate and interval       |
|:---------------------|------:|----:|----:|--------:|:------------------------|
| F1 text              | 80/80 |   0 |   0 |   0/640 | 0.00% \[0, 0\]          |
| Varint               | 80/80 |   0 |   0 |   0/640 | 0.00% \[0, 0\]          |
| Recent               | 80/80 |  25 |   1 |  26/640 | 4.06% \[2.34, 6.09\]    |
| Balance + permission | 80/80 |  99 |   0 |  99/640 | 15.47% \[14.06, 16.88\] |
| Qwen2.5-7B           | 80/80 |  61 |  70 | 131/640 | 20.47% \[17.97, 22.97\] |
| GPT-OSS-20B          | 79/80 | 102 |  64 | 166/632 | 26.27% \[22.63, 29.91\] |

**Table 2.** Matched subset at 512 bytes. FA counts approvals on reference denials and FD counts denials on reference approvals. Brackets give history-bootstrap intervals in percentage points.

Every valid model summary differed from its target state. Qwen nevertheless agreed on all eight decisions for four histories. GPT-OSS produced only four distinct raw strings in 80 attempts and one malformed answer. Its row therefore behaves like a near-constant output, not a summary of each prefix, and eight decisions are absent from its denominator in Table 2. All errors at this budget arose in the diagnostic probes. Restricting the denominator to probes gives `131/320` and `166/316`. Adding the controls halves the rates. Prompt format, quantization, decoding constraints and the probes preclude a general model ranking. Zero bootstrap variation for exact methods describes only this sample.

## Additional evidence and limitations

### Independent suffixes and large amounts

We ran a separate post hoc experiment [26] on the original 1,024 prefixes. Each suffix uses its own seed (90000 through 91023 in prefix order), without inspecting the prefix or reference decisions. Before each of eight purchases of 1 to 50 cents, we draw uniformly from grant, revoke, two slots for a cap edit and one for no edit. New caps range from 0 to 200 cents. We repeat the same draws with every monetary input in prefix and suffix multiplied by the integer part of the maximum unsigned 64-bit value divided by 200. This preserves the comparisons while stressing encoding size. These are paired transformations of the same histories.

At 16 bytes, text coverage fell from 888 to zero and varint coverage from 1,024 to 45. At 32 bytes, text coverage fell from 1,024 to 45 while varints and fixed binary covered all histories at both scales. Without a ceiling all three exact encodings restored identical fields and matched all 8,192 decisions per scale. Invoice replay approved 965 requests. Storing only the cursor, remaining room and permission produced 1,492 false approvals and four false denials per scale. A later cap edit can expose the missing spending total. These frequencies describe the generator alone.

Both existing native modes and a separate Python line interpreter agreed with the recorded aggregates. Four targeted sessions ending at the maximum cursor cover equal room with unequal spending, a cap below prior spending, revocation and regrant, and purchases at the integer limit. For the revoked pair in the introduction, the witness query returned no separator with zero, one or two events left and a three-event separator with three left. These checks extend the deterministic evaluation only.

### Earlier workloads

A separate study used 128 prefixes of 128 events and 32 subsequent events per prefix. F1 used 2,153 bytes against 120,313 input bytes and produced zero disagreements. Forcing permission on yielded 36 false approvals and seven false denials. Keeping room and permission produced 295 false approvals. Retaining eight events produced 363 false approvals and 27 false denials. A further 32-seed design used two correlated cuts per seed and 2,567 requests. An ordinary exact-fields implementation tied F1 on all 64 cuts. Empirical agreement alone cannot establish the scope of the proofs. In an earlier 16-history Qwen study, structured and constrained-sentence summaries each missed four of 64 decisions. We keep these workloads separate from the closing study.

### Other observers

A disclosure policy gates counts on both consent and delegation. A separate replay test agreed at eight restart positions for each of 4,096 histories. A two-member shared budget with logical time and deadlines matched 364 restart cuts per mode. For ordered approvals, a transition table agreed on 1,792 state-command pairs and 627 cuts. These checks probe different state spaces. Theorem 1 supplies no minimality result for them. For example, an authenticated group identity and a monotone time input are host obligations in the shared budget. A forged ready state can skip review in the approval workflow.

### Trust and counterexamples

An old but authentic checkpoint can predate a withdrawal. A separately protected current head can reject a stale application copy, yet a common administrator can roll both stores back. A lost response can follow a committed update. Authorizing a transaction does not atomically apply an external effect. A new audit question also changes the required memory. Grant followed by revoke and two revocations end in the same account but answer *Was permission ever granted?* differently. A decision-only representative must never be passed off as historical evidence.

## Reproducibility and review

The original study code is pinned to commit `ca7a8bf8f6bb` in the release artifact [21]. The separate stress test uses revision `774d80ca1e51`. The full suite ran on Ubuntu 24.04 under WSL2 on one x86-64 workstation. The isolated checkout reused a compiler after source, stage and digest comparisons and rebuilt the application. Independent hardware reproduction and external proof review remain open.

Run `python3 quickstart.py` and `python3 tools/validate.py --public` from the root. The second reruns the stress test with the Python interpreter, recomputes deterministic arms and checks recorded model arithmetic. It does not run inference or verify machine code. The build guide describes both native modes and the proof map links claims to contracts. The research directory contains the generator, protocol, aggregate results, prompt and weight digests, and ranking tests. The full suite rescored private synthetic journals. The paired protocol and aggregate counters are in `VALIDATION.md` and `validation_results.json` under `applications/forgetproof/research`. Independent regeneration requires compatible local weights and a new run. No weights or raw journals accompany the source.

### Threats to validity

The two modes share a specification and toolchain. A separate invoice-list implementation reduces implementation dependence but can share a mistaken reading of the policy. Scaling changes byte lengths but preserves the ordering of monetary comparisons. It does not sample arbitrary large amounts. The fixed generator and prompts do not establish robustness to a different history distribution. An independent replication could vary the distribution of cap decreases and the mix of edits and purchases.

### Editorial disclosure

OpenAI Codex assisted with literature search, manuscript preparation and validation tooling. The language models evaluated in the experiments are identified separately above.

## Conclusion

The shortest useful summary depends on what the next request can reveal. With one event left, an account needs only immediate capacity. With two, a grant or a limit edit can test hidden distinctions. With three, both edits can precede a purchase, exposing historical spending even after revocation. This progression gives a concrete test for any proposed checkpoint: identify the observations to preserve, then seek a legal continuation that separates two histories the checkpoint merges.

## References

1. Moonwon Choi, Seokho Jeong, Sian Choi and Seunggeun Lee. [ResidualAuth: What Authorization State Must Language Agents Preserve under Revocable Delegation?](https://arxiv.org/abs/2609.08062) *arXiv:2609.08062, 2026*.

2. Edward F. Moore. [Gedanken-experiments on sequential machines](https://doi.org/10.1515/9781400882618-006). *Automata Studies, Princeton University Press, pp. 129–153, 1956*.

3. John E. Hopcroft. [An n log n algorithm for minimizing states in a finite automaton](https://doi.org/10.1016/B978-0-12-417750-5.50022-1). *Theory of Machines and Computations, pp. 189–196, 1971*.

4. Michael L. Littman, Richard S. Sutton and Satinder Singh. [Predictive representations of state](https://proceedings.neurips.cc/paper/2001/hash/1e4d36177d71bbb3558e43af9577d70e-Abstract.html). *Advances in Neural Information Processing Systems 14, 2001*.

5. Cosma Rohilla Shalizi and James P. Crutchfield. [Computational Mechanics: Pattern and Prediction, Structure and Simplicity](https://arxiv.org/abs/cond-mat/9907176). *arXiv:cond-mat/9907176, 1999*.

6. Lihong Li, Thomas J. Walsh and Michael L. Littman. [Towards a unified theory of state abstraction for MDPs](https://ai.dmi.unibas.ch/research/reading_group/li-et-al-isaim2006.pdf). *International Symposium on Artificial Intelligence and Mathematics, 2006*.

7. Martín Abadi and Cédric Fournet. [Access control based on execution history](https://www.ndss-symposium.org/ndss2003/access-control-based-execution-history/). *NDSS, 2003*.

8. Fred B. Schneider. [Enforceable security policies](https://doi.org/10.1145/353323.353382). *ACM Transactions on Information and System Security 3(1), pp. 30–50, 2000*.

9. Andreas Bauer, Martin Leucker and Christian Schallhart. [Runtime verification for LTL and TLTL](https://doi.org/10.1145/2000799.2000800). *ACM Transactions on Software Engineering and Methodology 20(4), 2011*.

10. Martin Fowler. [Event sourcing](https://martinfowler.com/eaaDev/EventSourcing.html). *Enterprise application architecture essay, 2005*.

11. Ruoming Pang et al. [Zanzibar: Google’s consistent, global authorization system](https://www.usenix.org/conference/atc19/presentation/pang). *USENIX Annual Technical Conference, pp. 33–46, 2019*.

12. Charles Packer, Sarah Wooders, Kevin Lin, Vivian Fang, Shishir G. Patil, Ion Stoica and Joseph E. Gonzalez. [MemGPT: Towards LLMs as Operating Systems](https://arxiv.org/abs/2310.08560). *arXiv:2310.08560, 2023*.

13. Di Wu, Hongwei Wang, Wenhao Yu, Yuwei Zhang, Kai-Wei Chang and Dong Yu. [LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory](https://arxiv.org/abs/2410.10813). *arXiv:2410.10813, 2024*.

14. Xinyi Fan, Miri Liu, Ruozhen Yang, Siru Ouyang and Jiawei Han. [Can Agent Memory Systems Track Evolving State?](https://arxiv.org/abs/2608.19652) *arXiv:2608.19652, 2026*.

15. Yi Ting Shen, Kentaroh Toyoda and Alex Leung. [Revoked but Still Authoritative: An Empirical Study of Revocation Enforcement in Agent-Memory Systems](https://arxiv.org/abs/2609.08258). *arXiv:2609.08258, 2026*.

16. Tommaso Cerruti, Mika Okamoto and Ansel Kaplan Erol. [Agent Memory Is a Surface for Endogenous Authorization Laundering](https://arxiv.org/abs/2609.01836). *arXiv:2609.01836, 2026*.

17. Edoardo Debenedetti, Jie Zhang, Mislav Balunović, Luca Beurer-Kellner, Marc Fischer and Florian Tramèr. [AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents](https://arxiv.org/abs/2406.13352). *arXiv:2406.13352, 2024*.

18. Lucas Bourtoule, Varun Chandrasekaran, Christopher A. Choquette-Choo, Hengrui Jia, Adelin Travers, Baiwu Zhang, David Lie and Nicolas Papernot. [Machine Unlearning](https://arxiv.org/abs/1912.03817). *arXiv:1912.03817, 2019*.

19. Anthropic. [Rattle: compiler, AnTT and machine model](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56). *Software, revision 3237c1496bb7, 2026*.

20. Xavier Leroy. [Formal verification of a realistic compiler](https://doi.org/10.1145/1538788.1538814). *Communications of the ACM 52(7), pp. 107–115, 2009*.

21. Manish Ojha. [ForgetProof: Verified Policy Memory for AI Agents](https://github.com/Manish0Jha/forgetproof/tree/ca7a8bf8f6bb271f4e90822ff54865e2c2edb144). *Software and synthetic study, v0.2.0, revision ca7a8bf8f6bb, 2026*.

22. Qwen Team. [Qwen2.5 Technical Report](https://arxiv.org/abs/2412.15115). *arXiv:2412.15115, 2024*.

23. OpenAI. [gpt-oss-120b & gpt-oss-20b Model Card](https://arxiv.org/abs/2508.10925). *arXiv:2508.10925, 2025*.

24. Jean Berstel, Luc Boasson, Olivier Carton and Isabelle Fagnot. [Minimization of Automata](https://arxiv.org/abs/1010.5318). *arXiv:1010.5318, Section 4, 2010*.

25. Stripe. [Spending controls](https://docs.stripe.com/issuing/controls/spending-controls). *Issuing documentation, accessed December 2026*.

26. Manish Ojha. [Independent suffixes and scaled spending tests](https://github.com/Manish0Jha/forgetproof/tree/774d80ca1e5177737795e649e9a0e35d9cda7cc3/applications/forgetproof/research). *ForgetProof, revision 774d80ca1e51, 2026*.

## Companion materials

[LaTeX manuscript](../../../paper/main.tex) · [PDF](../../../docs/forgetproof.pdf) · [Proof map](../PROOF_MAP.md) · [Equivalence proof](theory/src/Lib.antt) · [Ranking and counts](MINIMALITY.md) · [Validation protocol](VALIDATION.md) · [Full results](FINAL_RESULTS.md) · [Earlier workloads](../BENCHMARKS.md) · [Replication](../REPRODUCTION.md) · [Open questions](../OPEN_QUESTIONS.md)
