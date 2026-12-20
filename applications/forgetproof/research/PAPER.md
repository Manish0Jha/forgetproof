# ForgetProof: preserving purchase decisions after discarding event history

Research working draft, December 2026. Results apply to synthetic inputs. Stage 0 and the proof-enabled binary reproduced the same experimental results.

## Abstract

What must a purchasing agent remember to preserve every future approval and denial? We study revocable permission, editable absolute caps and cumulative spending in a bounded unsigned 64-bit policy. At a common event cursor, AnTT proves a necessary and sufficient condition for agreement over all legal continuations within the remaining horizon. A separate counting argument gives a worst-case 129-bit fixed-width requirement when at least three events remain and all bounded accounts are considered. Rattle checks an operational session contract against the modeled calls of the native implementation.

In a closing study of 1,024 synthetic histories at a 32-byte ceiling, the native checkpoint agreed with full replay on all 8,192 decisions. Exact variable-length fields tied at 16 bytes and averaged 5.09 bytes versus 15.29 for native text. Both preserve the fields the policy needs. The proof addresses untested continuations under explicit assumptions. Compression depends on the encoding and sample. On 80 held-out histories two local summary procedures induced 131/640 and 166/632 decision errors, with one malformed summary excluded from the second denominator. These results concern a fixed observer and synthetic sensitivity tests. They establish neither general model rankings nor erasure. Reproduction used the same workstation. External peer review remains open.

## Question and setting

A summary saying “2,000 dollars remain” can be arithmetically accurate even when every purchase must be denied. It can also lose information needed to interpret a later absolute cap. We ask which historical distinctions can affect an observer who sees only future decisions.

The emphasis on future observations follows [predictive representations of state](https://proceedings.neurips.cc/paper/2001/hash/1e4d36177d71bbb3558e43af9577d70e-Abstract.html). [State abstraction for MDPs](https://ai.dmi.unibas.ch/research/reading_group/li-et-al-isaim2006.pdf) studies how abstraction interacts with the behavior one wants to preserve. Here the transition is deterministic, the observer is fixed, and future inputs may be adversarial within a grammar. [Machine unlearning](https://arxiv.org/abs/1912.03817) addresses training-data contributions to learned models. We leave model weights unchanged. We make no priority claim.

## Model and claim

Let M be 2^64 − 1. An account has cap c, cumulative approved spending p and permission b. All amounts are integers in cents between zero and M. Initially both amounts are zero and permission is off. Grant and revoke set b. A limit edit replaces c even if c falls below p. A positive request x succeeds exactly when b holds and p + x ≤ c in natural arithmetic. Only success adds x to p. All accepted events, including denied purchases, consume one consecutive sequence number. The version and cursor travel with the account.

For legal prefix H and continuation U with |H| + |U| ≤ M, encode the account reached after H with cursor |H|. Decoding and running U yields the same codes and final account as replay from the start. The proof derives field bounds by induction, applies a decimal round trip, then uses the fact that folding a concatenation equals folding its second part from the first part's final state. See [reachable_restart](theory/src/Lib.antt), [serialized_restart](theory/src/Codec.antt) and [restart](../formal/specs/Lib.antt). The modeled codes include policy updates. The CLI prints purchase decisions only.

### What is observable before exhaustion?

Write r = max(c − p, 0), a = r if enabled and zero otherwise, and q = p if enabled and M otherwise. For two states at the same cursor, the following equalities suffice for identical purchase decisions.

| Events remaining | Equal quantities needed by this criterion |
|---|---|
| 0 | None |
| 1 | a |
| 2 | a, r, q |
| 3 or more | a, r, q, p |

A positive purchase tests a directly. Grant exposes r. A new cap can distinguish q by setting the cap one cent above the smaller effective spend and requesting one cent. Grant followed by a cap edit exposes p even after revocation. The longest case is closed under every legal transition, so induction extends it to arbitrary suffixes. The [native selector](../native/specs/Lib.antt) encodes these four ordered probes in Emit. Its NONE branch requires zero gaps at every affordable probe length. The [finite_none, necessary and minimal theorems](theory/src/Lib.antt) establish equivalence and constrain collisions in any exact deterministic store of bounded accounts. Equal decisions need not imply identical serialized states.

For M the maximum unsigned amount, write T=(M+1)(M+2)/2. Counting the triangular set of spending and available room pairs gives 1, M+1, T+M and 2T−1 observable classes at horizons zero, one, two and three or more. For u64 these require 0, 64, 128 and 129 fixed bits respectively at a common known cursor. The [counting argument and constructive ranking](MINIMALITY.md) are separate from the checked equivalence. Reachability of all classes requires enough prefix space. Five events suffice. This bound excludes hidden storage, provenance and audit queries.

## Evaluation

[Reproduction and workload definitions](../BENCHMARKS.md) give exact seeds, wire sizes and errors. Each method processes the same 32 future events after each 128-event history. The independent Python oracle retains approved purchases and resums them. All candidate continuations execute in the same Rattle binary. This controls for transition differences while leaving a risk of correlated specification errors.

| Representation | False approvals | False denials | Total disagreements |
|---|---:|---:|---:|
| F1 | 0 | 0 | 0 |
| Force permission on | 36 | 7 | 43 |
| Keep headroom and permission | 295 | 0 | 295 |
| Replay eight recent events | 363 | 27 | 390 |

The 128 F1 checkpoints used 2,153 bytes compared with 120,313 input bytes. Forcing permission on used the same space and changed decisions. The headroom variant used fewer bytes but lost actual spending. A single erroneous approval can affect later denials, so errors are dependent. These workloads do not estimate real deployment error rates. A recent-event window is exact when it contains the whole history. These first three baselines are deterministic.

## Delegation and recovery

A second policy simulates record counts with independent consent and delegation. [Gates](theory/src/Gates.antt) proves continued denial after either withdrawal until a corresponding regrant. A local tool submits counts under one host-selected scope. The host authenticates state, serializes updates and checks a separately protected head. [Tests](../native/check_host.py) cover rollback of a replica and interruption before commit. A simultaneous rollback of both databases is outside the assumptions. A lost reply can leave committed usage. No external effect is attempted.

## Evidence boundaries and next experiments

The two AnTT kernels checked mathematical definitions. [Canonical acceptance](theory/src/Canonical.antt) uses decode and re-encode. The native parser accumulates digits with overflow checks. The compiler checks its continuation digit contract, and strict_field establishes a modeled round trip for space-delimited fields using that contract. The generated main guarantee now pins Session, a relation on actual exchange traces and exit codes. It enforces header parsing, ordered transitions, announcements, checkpoint output and W1 selection on completed executions. The byte-list inverse proofs and operational trace proofs use distinct interfaces. Byte mutations and partial writes are execution evidence. The MIR translation trusts an extractor. The last two bootstrap stages matched. Rattle accepted the policy and native targets, including the D1 transition and decimal helpers. The verdict must be interpreted against the actual contracts and [trusted base](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md), including the [limited entry contract](../PROOF_MAP.md).

A future independent group should vary the distributions and implement a second decoder without consulting the simulator. Physical erasure, authenticity of human consent, and agent behavior outside this interface remain separate research questions.

### Supplementary disclosure validation

An independent oracle resolved the latest grant and quota edits by backward search and summed prior approvals. Starting with consent, delegation and quota two, the verified binary agreed at all eight cut positions for each of 4,096 histories with four additional events. An official Python MCP client observed approval followed by denial after host cancellation across server restart. These are bounded execution results. [Reproduction details](../RESULTS.md#independent-disclosure-replay-and-sdk-interoperability) include the alphabet and software version through the linked scripts.

## Additional matched experiments

To isolate the contribution of formalization, we included a straightforward exact-fields implementation. It tied the verified representation on every tested decision. The benefit of the proofs is the scope of the mathematical claim beyond the sample. In the [expanded design](../BENCHMARKS.md), 32 seeds with two correlated cuts per seed yielded 2,567 requests. Both exact representations matched on all 64 cuts. Assuming permission caused 18 false approvals and two false denials. Keeping headroom lost state at 56 cuts but changed decisions at only 24. A 100,000-event stream exercised throughput with just 100 approvals over 35,183 requests. Sparse positive outcomes limit the sensitivity of aggregate accuracy.

The [local generation protocol](STUDY.md) predates the held-out run. We asked Qwen2.5-7B-Instruct to encode the same 16 histories in structured and constrained sentence form, then used the native transition for both. Each method produced 16 parseable states, all different from the target. Each missed only 4 of 64 decisions, two false approvals and two false denials. The empirical 95% paired interval for excess error was 1.56–10.94 percentage points for each method, resampling histories. Structured responses used 626 bytes and 248 completion tokens, sentences 1,234 bytes and 344 tokens. The exact checkpoints used 233 bytes including cursors and LF. No token-equivalence claim follows. Supplying gold state directly to the model still yielded six malformed vectors out of 16 and 16 disagreements on 40 comparable decisions. [Full denominators](STUDY_RESULTS.md) matter because dropping invalid generations would bias a decision comparison. One small synthetic sample and one model cannot rank general memory systems.

[Agent integration](../AGENT_DEMO.md) exercises tool selection independently of summarization. The host enforces authorization for synthetic counts even when tool arguments are adversarial. A separately permissioned [authority](../AUTHORITY.md) serializes edits and stores retry receipts. It shares a physical host and privileged administrator with the application. Losing the authority or restoring its own old image defeats availability or freshness respectively.

## Shared state

G2 fixes two members per group. The sufficient tuple adds logical time and exclusive deadlines to a shared cap and total. For a fixed group key, [sufficient](theory/src/Group.antt) equates each future status sequence from the tuple to repeated prefix replay by induction. charge_once bounds the updated total and requires an unexpired member. Other groups make identity transitions. The proof assumes a trusted binding from identities to keys, monotone time input and serialization. [All 364 restart cuts](../BENCHMARKS.md#shared-budget-regression) matched an independent invoice-list oracle per compiler mode. Neither finite tests nor a step theorem establish concurrent database correctness.

## Relationship to prior work

* E. F. Moore’s *Gedanken-Experiments on Sequential Machines* (Automata Studies, 1956) distinguishes states by observing outputs under chosen inputs. Our observer sees future decisions at a common cursor. The remaining cursor bounds the length of a distinguishing experiment. J. Hopcroft’s *An n log n algorithm for minimizing states in a finite automaton* (1971) solves finite automaton minimization. We exploit the algebra of this policy and do not enumerate or minimize its automaton.
* [Shalizi and Crutchfield](https://arxiv.org/abs/cond-mat/9907176) study sufficient predictive states for stochastic processes. We quantify over legal interventions with deterministic outcomes. The common idea is to preserve information relevant to a defined future observation.
* [Fowler's event sourcing account](https://martinfowler.com/eaaDev/EventSourcing.html) describes replay and snapshots. Dropping the prefix sacrifices reconstruction and arbitrary retrospective queries. A new policy may need information the old state lacks.
* [Zanzibar](https://www.usenix.org/conference/atc19/presentation/pang) addresses causal ordering of authorization decisions and changes at distributed scale. Our host instead serializes operations per local scope and assumes a protected current head. A revocation cannot recall a previously authorized external effect.
* [MemGPT](https://arxiv.org/abs/2310.08560) manages context across memory tiers. Our interface deliberately limits what future questions the agent can ask. It neither retrieves missing history nor modifies training contributions.
* [Leroy's account of CompCert](https://xavierleroy.org/publi/compcert-CACM.pdf) separates preservation of source semantics from application correctness. Our evidence likewise depends on the actual source contracts. A compiler verdict cannot strengthen an underspecified postcondition.

Our candidate scientific contribution is the policy-specific horizon criterion and its checked necessity and sufficiency arguments together with a controlled comparison of state errors and observable errors. The OS adapter, local tool integration and reproduction harness are engineering contributions. This targeted literature review cannot establish priority.

## Reproducibility and review

Follow the [runbook](../README.md), [protocol](../PROTOCOL.md) and [same-host reproduction record](../REPRODUCTION.md). Compare deterministic results before inspecting latency. The reviewed unit is a synthetic policy decision. No inference about physical deletion, compliance or arbitrary future agency is justified. Independent physical validation and external review remain future work.

## Closing study

The [paired challenge](FINAL_RESULTS.md) used 1,024 distinct synthetic prefixes and six storage ceilings from 16 to 512 bytes. At 32 bytes the native checkpoint and both exact binary alternatives preserved all 8,192 decisions. At 16 bytes the native format covered 888 histories and unsigned varints covered all 1,024. Varints averaged 5.09 bytes including cursor on these small inputs. There is no unique compression advantage for a textual checkpoint. The contribution is a criterion for which distinctions must survive.

The [protocol](VALIDATION.md) fixes the first 80 seeds for model evaluation. Prefix length cycles across four sizes. The future cap depends on the reference spend and control requests depend on earlier outcomes. This construction balances decisions while introducing correlations. It cannot estimate deployment error rates.

At 512 bytes recent history made 268 errors and a balance with permission made 1,193. Complete compressed replay fit and tied exact checkpoints. In a held-out subset of 80 histories the Qwen summaries led to 131 errors in 640 decisions and GPT-OSS to 166 in 632 with one malformed summary. The latter produced just four distinct strings under a direct-final prompt. Both lost the exact state on every valid trial. Every observed error at this budget fell in the first four probes. The balanced control requests therefore halved the measured disagreement rate compared with the probes alone. These are comparisons of specific summary procedures on a constructed distribution. They cannot rank general model capabilities.

The [second policy](../workflow/README.md) requires ordered approval by separate roles and permits terminal cancellation. Its AnTT proof relates full replay to continuation from a stage. A separate transition table agreed with the Rattle executable on 1,792 state-command pairs and 627 restart cuts. An unauthenticated ready checkpoint can skip approval. F1 also loses the distinction between two revocations and a grant followed by revocation. These [counterexamples](REVIEW.md) show why a fixed observer and trustworthy recovery are essential.
