# ForgetProof preprint verification record

This author-maintained record covers the [LaTeX manuscript](../main.tex), [reading edition](../../applications/forgetproof/research/PAPER.md) and [PDF](../../docs/forgetproof.pdf). It records reproducible checks and open questions. External peer review and reproduction on unrelated hardware remain outstanding.

## What is specific to F1?

[ResidualAuth, Proposition 3](https://arxiv.org/pdf/2609.08062#page=16) transfers a language lower bound to a monitor whose invalid commands leave live state unchanged. [Moore equivalence of order h](https://arxiv.org/abs/1010.5318) supplies a classical finite-horizon comparison. F1 asks for equality of purchase decisions at a common cursor under grants, revocations, absolute cap edits and cumulative spend. Denials consume a position. The threshold tests characterize the classes and achieve a maximum shortest witness length of three. This is a policy-specific result. We make no priority claim or general claim about AI memory.

## Evidence by claim

| Claim | Evidence | Boundary |
| --- | --- | --- |
| Theorem 1 and Corollary 1 | [Proof map](../../applications/forgetproof/PROOF_MAP.md) and [theory declarations](../../applications/forgetproof/research/theory/src/Lib.antt) | Bounded legal streams, common position, purchase observer |
| 0, 64, 128 and 129 bits | [Counting and ranking](../../applications/forgetproof/research/MINIMALITY.md) | Separate mathematical argument over the full account domain at a known cursor. General counts and ranking code have no kernel proof. |
| Original evaluation | [Frozen study](https://github.com/Manish0Jha/forgetproof/tree/ca7a8bf8f6bb271f4e90822ff54865e2c2edb144) and [coverage tables](../../applications/forgetproof/research/FINAL_RESULTS.md) | 1,024 histories, including the 80 model cases. Raw synthetic journals and weights are excluded. |
| Post hoc evaluation | [Protocol and code](../../applications/forgetproof/research/sensitivity.py) and [recorded results](../../applications/forgetproof/research/sensitivity.json) at 774d80ca1e51 | Same prefixes at two scales. No new model answers or independent population sample. |

## Reproduction

From the repository root on Python 3.12 run

```bash
python3 quickstart.py
python3 tools/validate.py --public
python3 -B -m applications.forgetproof.research.sensitivity
```

The public checks recompute deterministic comparisons, small-domain partitions and 40,008 rank round trips. They check model arithmetic from recorded counters. [Build both binaries](../../BUILD.md) for the optional comparison, then run

```bash
a=applications/forgetproof
python3 -B -m applications.forgetproof.research.sensitivity --binary "$a/.build/forgetproof-reference"
python3 -B -m applications.forgetproof.research.sensitivity --binary "$a/.build/forgetproof-verified"
```

On Linux x86-64 the Python line interpreter and both previously built native executables matched the recorded file. Each run checked the exact decodings against invoice replay for 8,192 decisions per scale, tested four boundary sessions and checked the revoked pair at four horizons. Varint coverage at 16 bytes fell from 1,024 to 45. No older study inputs or counters were replaced. This revision did not rebuild the proof toolchain, replay private journals or perform inference.

## Remaining limits

The two native modes share a specification and toolchain. A clean checkout on the same machine does not provide independent hardware replication. Further tests could vary the frequency of limit changes or derive a separate partition for shared budgets. No such generalization is established here. The [publishing guide](../../PAGES.md) covers local compilation and website checks. The author still needs to review arXiv's own preview before submission.
