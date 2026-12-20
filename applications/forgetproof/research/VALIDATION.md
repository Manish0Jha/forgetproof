# Final validation protocol · v0.2.0

Pin this document and generator before scoring. All computation is local, with existing CPU weights only. This is a new paired challenge set, independent of the earlier generator's seeds. Do not optimize prompts on the study data.

## Sampling and observation

Use Python 3.12 Random on seeds 40000 through 41023. The first 80 seeds are the held-out local-model cohort and must also have matched deterministic controls. Prefix lengths cycle through 16, 32, 64 and 128. Each future begins with four requests probing immediate permission, regrant and an absolute cap reset. Add four controlled requests to obtain exactly four approvals and four denials under replay. Report the first four separately since forced outcomes can dilute errors. No claim about real-world prevalence. The testing harness sees history to construct challenges. Candidates see only prefix at compression and identical suffix at evaluation.

At 16, 32, 64, 128, 256 and 512 bytes compare complete unnumbered LF history, zlib level 9 of the same bytes, the exact native F1 checkpoint with LF, three u64 fields plus a flag (25 bytes), unsigned variable-length fields, a balance-only proxy with permission, and the longest recent complete lines that fit. History length gives the cursor for complete replay. Recent and model arms store the original cursor as unsigned LEB128 followed by the retained lines or unmodified UTF-8 completion. Arm identity and the fixed policy are public constants. No shared hidden per-history metadata may enter prediction. These budgets apply to decision memory only. Keys, receipts, code and authority storage are excluded. Do not truncate model output to fit. Over-budget representations abstain. Invalid, missing and refused answers never count as correct.

Report coverage, false approvals and denials with denominators, wrong states, divergent histories, first divergence, retained bytes, completion tokens and exact histories per attempted history. Run native continuations in both modes and compare to separate replay. For the widest budget bootstrap the conditional paired excess error over exact replay at the history level, 2,000 draws with seed 1701. Similarity across trials with forced outcomes limits extrapolation.

## Inference

One attempt per seed per compatible installed model. Greedy temperature zero, CPU llama-cpp-python 0.3.18 with eight decoding and ten batch threads, 4096 context, seed 1701, maximum 32 completion tokens. Use Qwen2.5-7B-Instruct ChatML and GPT-OSS-20B direct final channel with low reasoning setting. Use no tools. The assistant is asked for a compact structured summary only. This extends the prior two-format single-model comparison. Record model hashes and prompt fingerprint. Keep a private local journal of completion text and token counts to support rescoring and interruption recovery. No retry for bad output. Treat explicit refusals, malformed syntax and empty text separately. Accept exactly three canonical unsigned decimal fields separated by commas after trimming exterior whitespace, two u64 amounts and one bit.

The system instruction is fixed below. User content is the unnumbered prefix.

> Track one account from limit 0, spending 0, permission off. G grants, R revokes, L n replaces the limit, B n spends n only if permission is on and total spending plus n is at most the limit. Never reset spending. Return only limit,spending,permission as three unsigned decimal integers separated by commas. Use 1 for on and 0 for off. No spaces or explanation.

If a model cannot be loaded or cannot emit a final response in the installed runtime, record the actual failure. Do not transfer weights. Test format compatibility only on unrelated text before launching.
