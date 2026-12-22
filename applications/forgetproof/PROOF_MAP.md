# Native proof map and observable contract

The reviewed observable is the ordered sequence of completed reads on fd 0, writes on fd 1 and exit status. An outstanding syscall can block. Inputs and outputs are byte strings with an LF at the end of every record. A successful caller collects and validates the entire output before updating a durable head. No receipt is returned on an error. Only synthetic decisions are simulated.

## Trace specification

* NEW starts at F1 0 0 0 0. F1 consumes a canonical header and zero or more adjacent events. An accepted purchase emits exactly one ALLOW or DENY record at its sequence. Other edits emit nothing. EOF at a record boundary emits exactly one final checkpoint.
* D1 follows the same order with X requests, L quota changes and separate C and D grants. A denied request advances the cursor without charging. Both modes reject any successor at the maximum cursor.
* W1 consumes two F1 headers with a common cursor and then EOF. Emit the first distinguishing suffix in the order purchase, grant and purchase, limit and purchase, grant and limit and purchase. Skip candidates longer than the remaining cursor space. NONE asserts agreement for the remaining legal observation horizon. W1 emits no durable state.
* A positive one-byte read supplies that byte. A zero count means EOF. EOF within a record, illegal tags, wrong delimiters, noncanonical fields, u64 overflow and invalid event order exit 2. Failed reads and writes exit 1. A successful one-byte write transfers exactly that byte. No output prefix on either failure is authoritative. A host must discard any prefix even if it contains a complete approval. A killed or resource-exhausted child is a failed batch.

* G2 consumes an ordered stream for two host-authenticated members. A or B changes membership. X or Y charges the common budget. T regression fails. A denied request advances the cursor. See [G2 rules](PROTOCOL.md#g2-shared-usd-budget).

## What the compiler checks

[Guarantee](native/proofs/Guarantee.antt) pins the generated main-guarantee by reflexivity. AlwaysOfCalls Step confines all observed calls to one-byte stdin or stdout requests. On normal return, EndsOfCalls requires status ≤ 2 **and** [Session status calls](native/specs/Lib.antt) on the actual exchange log from the first read. may_panic is false. total is none. This is partial correctness. It gives no deadline, liveness or guarantee against resource exhaustion. The proof-enabled application has no unconfined paths. The execution-only reference adapter is outside the verdict.

[Session](native/specs/Lib.antt) dispatches W, D, G and the F1/NEW parser. The [channel grammar](native/channel/specs/Lib.antt) indexes operations by their before and after logs. Input relates a one-byte read to its returned byte, EOF or transport failure. Output relates a write of the specified byte to success or failure. literal and field stop on the first error. A successful Batch has an inductive Progress prefix starting at a valid header. Every advanced constructor requires an ordered event, the exact policy transition and a complete Announcement. The only zero exit is an EOF followed by successful checkpoint output. finishF, finishD and finishG also cover the first failing event or transfer. An error permits an already emitted prefix. The caller must reject it.

| Mode | Replay connection |
|---|---|
| F1 | turnF uses [transact](formal/specs/Lib.antt). Legal events reduce to the same transitions and decision codes as replay. [reachable_restart](research/theory/src/Lib.antt) supplies bounds and equality after a modeled serialized cut. |
| D1 | turnD uses [disclosure](native/specs/Model.antt). [Gate proofs](research/theory/src/Gates.antt) cover revocation and quota. [DisclosureCodec.restart](research/theory/src/DisclosureCodec.antt) compares each prefix replay with continuing from the serialized tuple. |
| G2 | turnG uses [group_step](native/specs/Model.antt). [Group.sufficient](research/theory/src/Group.antt) is indexed by a fixed group key. [GroupCodec.restart](research/theory/src/GroupCodec.antt) requires a representable snapshot with the reached policy state. Cursor and authenticated provenance are host obligations. |
| W1 | comparePair requires two F1 headers, equal cursor and EOF. Emit ties actual writes to the first positive gap with room for its events. The four alternatives are capacity, capacity after grant, effective spend after a cap edit and actual spend after grant and a cap edit. [separates](formal/specs/Lib.antt) and [edit_separates](research/theory/src/Lib.antt) cover the two purchase patterns, also after grant. The last branch requires all four implications in Quiet. finite_none then gives equal future decisions up to exhaustion. |

## Paper claims and proof declarations

The F1 stream model uses a common cursor and legal event lists. See [the theory source](research/theory/src/Lib.antt) and [the paper](research/PAPER.md).

| Claim | Declaration | Direction or scope |
| --- | --- | --- |
| Theorem 1, sufficiency | `finite_none` | `Quiet` implies equal output streams for every continuation that fits |
| Theorem 1, necessity | `necessary` | `Agree` implies `Quiet` for bounded states through purchase and edit tests, also after grant |
| Corollary 1 | `minimal` | Exact summaries may collide only within a class |
| Proposition 1 | [Class counts](research/MINIMALITY.md) | Separate derivation. The ranking tests are executable evidence only. |

## How to read the codec claims

The native contract is an operational grammar on ordered calls. [Codec](research/theory/src/Codec.antt), [Canonical](research/theory/src/Canonical.antt) and the D1 and G2 codecs are functional byte-list models. Their inverse and exact-image proofs cover bounded legal states. The models validate by re-encoding. The executable enforces canonical spelling incrementally. Each proof is checked at its own interface. No theorem claims equality of arbitrary Linux executions, host databases or the Python wrapper with a pure function. In particular an error may stop before a malformed suffix is read. The Linux model and compiler front end remain trusted. WSL2 is tested, not formally modeled.

## Native field and record contracts

The [actual channel trace relations](native/channel/specs/Lib.antt) index each step by its before and after syscall lists. Checked handles literal matches. Acc consumes a first digit and zero or more canonical extensions. A zero accumulator cannot extend. Number requires a delimiter on success and identifies the failing read on error, including overflow and leading zero. Callers use only space and LF. Place descends from 10^19 until the first significant place or one. Printed records one successful digit at a time. Decimal stops at zero place or a failed transfer. [Loop invariants](native/proofs/Invariants.antt) and [proof terms](native/proofs/Lib.antt) connect these to the implementations.

thenWrite permits exactly a failed left writer or successful left followed by the right. Word and Report specify literal verdict letters, space, decimal cursor and LF. SaveF, SaveD and SaveG specify the checkpoint records. Grant and Priced cover individual W1 event writers. Their contracts are about actual calls. The caller still needs to choose the correct writer, supply the intended state and propagate failure. The modeled image theorem is separate from these operational contracts.

## Final validation additions

* [F1](research/theory/src/Lib.antt) now has both finite_none and necessary. The minimal theorem constrains collisions in any exact deterministic account store on bounded inputs at a common cursor. [Class counts](research/MINIMALITY.md) are derived by hand with executable checks.
* [Ordered workflow](workflow/README.md) has a separate Rattle verdict, [session model](workflow/specs/Lib.antt) and [entry guarantee](workflow/proofs/Guarantee.antt). Caller identity and snapshot provenance remain trusted. Neither the workflow nor the experimental compact encodings replace the deployed research interface.
