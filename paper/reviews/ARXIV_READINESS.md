# ForgetProof pre-submission review

**Recommendation — revise, then post on arXiv.** The strongest contribution is a precise answer to a practical question. When can a purchasing agent discard its history and still make exactly the same future authorization decisions after restart?

Team, please claim the review tasks below and record the evidence for each one before we submit. Allow roughly one to two weeks for a focused revision, depending on independent verification. The suggested roles are open for volunteers.

This is an AI-assisted assessment of [the v0.2.0 manuscript](../../applications/forgetproof/research/PAPER.md) and its supporting materials. The ratings are subjective. They do not predict acceptance. arXiv provides moderated preprint distribution. Peer review is a separate step.

## What should lead the paper

**If two valid F1 accounts at the same event position can ever disagree on a future purchase, at most three legal events suffice to expose the difference.** Lead with this theorem. The existing abstract states it clearly. Give it equal prominence in the title and introduction.

Consider two accounts with permission revoked and $2,000 of room each. One has spent $3,000 of $5,000. The other has spent $1,000 of $3,000. Grant permission, set both caps to $2,000, then request $1. The first account denies the request and the second allows it. Ask readers what information a checkpoint needs to preserve that difference. This example also shows why three events can be necessary. A grant and purchase alone see equal room, and a cap edit and purchase alone leave both accounts disabled.

The [memory derivation](../../applications/forgetproof/research/MINIMALITY.md) gives a second useful result.

| Legal events remaining | Minimum worst-case fixed width | What a future request can reveal |
| --- | ---: | --- |
| 0 | 0 bits | No further decisions |
| 1 | 64 bits | Current purchasing capacity |
| 2 | 128 bits | Room after a grant or spending exposed by a cap change |
| 3 or more | 129 bits | Spending even when permission starts revoked |

These widths assume the full bounded 64-bit account domain, a known common cursor, a fixed scope, deterministic decisions and no hidden store. For reachable prefixes the counts are tight once at least five events have occurred. Earlier prefixes may have fewer reachable states. The observer sees purchase decisions only. Audit queries, exact ledger reconstruction and deployment security require separate analysis.

## Before submitting

### 1. Research lead — clarify novelty

- [ ] Compare the closest prior work directly in the introduction. [ResidualAuth](https://arxiv.org/abs/2609.08062) already studies future authorization equivalence and memory bounds for revocable delegation. Explain how editable absolute caps and cumulative spending yield the F1 partition and the three-event bound. Retain the existing discussion of Moore and Hopcroft.
- [ ] Check related work on finite-horizon machine equivalence, authorization monitors and spending policies. Record the closest overlapping theorem and what it leaves open. Avoid priority claims until that search is complete.
- [ ] Ask a reader outside the project to explain which result is specific to F1 after reading only the abstract. Revise if they infer a universal bound for AI memory.

### 2. Formal methods reviewer — check the proof boundary

- [ ] Use the [proof map](../../applications/forgetproof/PROOF_MAP.md) to connect both directions of the equivalence theorem to checked declarations. Have a second reviewer inspect the three-event example, the maximum-spend overlap and caps below prior spending.
- [ ] Follow the [native build guide](../../BUILD.md) on a separate machine. Record the commit, platform, pinned compiler, both build modes, negative controls and binary-to-verdict results. Document any skipped checks and narrow unsupported claims.
- [ ] Label the class counts and bit widths as a separate mathematical derivation wherever they appear. The machine-checked equivalence criterion and the Python ranking tests provide different kinds of evidence.

### 3. Evaluation lead — make the comparison reproducible

- [ ] Reconcile the [results table](../../applications/forgetproof/research/FINAL_RESULTS.md) with the manuscript. Across 1,024 synthetic histories, the native text checkpoint matched all 8,192 replay decisions at 32 bytes. At 16 bytes it fit 888 histories. The variable-length encoding fit and matched all 1,024 at 16 bytes. Show coverage alongside correctness.
- [ ] Explain why 16 bytes can work on this sample despite the 129-bit bound. The benchmark uses variable-length records for sampled values and includes the cursor. The theorem covers every bounded account at a known cursor with a fixed width.
- [ ] Separate deterministic replay, recorded model arithmetic and fresh inference. Identify the 80 model histories as a subset. State which journals and weights are unavailable and which findings another lab can reproduce from the repository.
- [ ] If time permits, add a sensitivity check with large amounts, cap decreases and future requests chosen independently of reference outcomes. Preserve the original benchmark for comparison.

### 4. Manuscript owner — prepare the submission

- [ ] Prefer **ForgetProof: Minimal Decision-Preserving Memory for Agents with Revocable Spending Authority**. A shorter alternative is **ForgetProof: Exact Memory Bounds for Revocable AI Agent Policies**. If using the broader title, specify the purchasing policy in the opening sentence.
- [ ] Align the [LaTeX source](../main.tex), Markdown manuscript and [PDF](../../docs/forgetproof.pdf). Remove stale working-draft and pending-access wording once the release is accessible. Fix the Markdown command to use two ASCII hyphens in `python3 tools/validate.py --public`.
- [ ] Build from the submission files in a clean directory. Verify citations, artifact links, revision identifiers, author details and the assistance disclosure. Keep the study revision distinct from later documentation commits.
- [ ] Consider `cs.LO` as primary for the formal result and `cs.CR` for the authorization audience. Consider `cs.AI` only if the final paper makes a substantial agent-specific contribution. Check [arXiv category descriptions](https://arxiv.org/category_taxonomy) before selecting cross-lists.

## Evidence checked during this review

On Linux x86-64 at revision `5a325497ffff094cb4b7cada3449536a20106af3`, `python3 quickstart.py` passed eight tests. The saved checkpoint was `F1 5 500000 300000 0` and the restart produced DENY, DENY, ALLOW, DENY.

`python3 tools/validate.py --public` passed the Python comparisons across seven methods and six byte ceilings, small-domain refinement for maxima 0 through 32 and horizons 0 through 4, 40,008 ranking checks, local links and recorded model arithmetic. This review did not rebuild native proofs, replay private journals or run fresh inference.

## Assessment and next research steps

| Dimension | Score out of 10 | Main reason |
| --- | ---: | --- |
| Originality | 7 | Concrete policy-specific theorem with close conceptual prior work |
| Mathematical rigor | 8 | Checked equivalence with separately derived counts |
| Practical relevance | 9 | A restart can change a financial authorization decision |
| Experimental evidence | 7 | Strong deterministic comparisons on a limited synthetic distribution |
| Reproducibility | 8 | Public checks run locally, with some study evidence unavailable |
| arXiv readiness | 8 | Focused contribution with a manageable revision list |
| Top-tier conference readiness | 5 | Generality and independent evaluation need more evidence |

For a stronger conference paper, machine-check the class counts and ranking argument, then derive a second policy's equivalence classes and shortest distinguishing sequences. Shared budgets are a useful candidate. Identify which assumptions make a short witness possible before generalizing across policies. These extensions can follow the first preprint.

**Submission decision.** Please return the revised PDF, a short comparison with the nearest theorem and a verification record listing passes, failures and omissions. Proceed once the team can support every headline claim and has resolved or disclosed remaining gaps.
