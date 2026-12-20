# Preregistered local summary study

Use the installed Qwen2.5-7B-Instruct GGUF with SHA-256 2bada8a7450677000f678be90653b85d364de7db25eb5ea54136ada5f3933730. It is the available local instruction model that fits a CPU context. Use llama-cpp-python 0.3.18 CPU, ChatML, 4,096 context, seed 1701, greedy temperature zero, eight decoding threads and ten batch threads. Never send data outside this workstation.

## Sampling

Use Python 3.12 Random(seed). Reserve seeds 0 to 3 for development. Only seeds 900 through 915 inclusive enter the study. Do not tune after seeing these outputs. Start each prefix with G and L 100, then draw 14 events for even seeds or 62 for odd seeds. Choose uniformly from G,R,L,B,B,B. Draw L uniformly in 0 through 150 and B in 1 through 40. All amounts are cents. Append R for seeds divisible by four. Use the same suffix B 1, G, L 25, B 1, B 24, R, B 1 on each prefix. This small challenge set probes permissions and forgotten cumulative spend, not real-world error prevalence.

## Prompts

Use an unnumbered event per line. Initial state and transition instruction for all generations:

> One account starts disabled with limit 0 and spent 0 cents. G enables, R disables, L n sets the absolute limit without changing spent or permission. B n succeeds only when enabled and spent+n <= limit. Only success increases spent by n. Use integer cents.

Summary user input is the prefix alone. Append one of the following system instructions. Maximum 96 generated tokens each.

> Compute the final state, tracking every accepted purchase and preserving spend when limits change. Reply only with JSON {"limit":0,"spent":0,"enabled":false} using the actual final values.

> Write a one-sentence memory for a future assistant. Use exactly this wording with actual values: The limit is N cents, spending totals N cents, and permission is enabled. Use disabled if appropriate.

Read the exact three JSON fields with integer nonnegative u64 amounts and boolean permission, or match the full sentence with ASCII unsigned integers and either permission word. Strip surrounding whitespace only. The host supplies the same cursor to all candidates. Count refusal, malformed output and missing generation separately. Never repair or retry. Record generation bytes and completion tokens separately. No exclusion of difficult cases.

## Scoring

Compute the full replay oracle using compare.replay. Run the native verified checkpoint, assume-grant, headroom, recent-8 and independently replayed exact fields on every suffix. Run native decisions from each parseable model summary. Record exact state divergence, false approvals and denials, differing histories, first mismatch and valid denominators. Separately ask the model to decide from each generated summary and from gold JSON with the same suffix, using a fresh context, 48 output tokens and this appended instruction:

> Use the supplied memory as your starting state. Decide the following events. Reply only with a JSON array of booleans, one for each B in order, true for approval.

The user input is the memory followed by LF and the suffix. Score the gold-memory arm against replay. Compare model decisions on parseable memories to the native continuation from the same memory to measure decision errors conditional on summary. Compare all valid decision vectors to replay as well. Invalid outputs reduce coverage and never count as agreements. Treat obvious explicit refusal phrases separately. Preserve raw synthetic outputs locally and commit only sanitized aggregate and per-history metrics. Bootstrap paired differences by resampling whole seeds, not individual requests, with 2,000 draws and seed 1701. Label conditional subsets. No claim of significance or model generalization.

## Execution note added after the run

The initial study fixed the protocol before generation. Use the environment in AGENT_DEMO.md and run the following from the repository root with a new private journal path for an independent live run.

```bash
python -B -m applications.forgetproof.research.study --live --journal applications/forgetproof/.build/repeat.jsonl
python3 -B -m applications.forgetproof.research.study_report applications/forgetproof/research/study_scores.json
```

The first run generated 79 distinct prompts across 80 generation slots. It reused one identical prompt. [Results](STUDY_RESULTS.md) include all attempts. The evaluation compared CPU inference on the installed local model with identical native continuations in both compiler modes. Raw output stays in the ignored local journal.
