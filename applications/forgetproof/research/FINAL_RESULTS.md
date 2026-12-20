# Final validation · v0.2.0

The [protocol](VALIDATION.md) and [generator](challenge.py) were frozen before scoring in the original study. Two native compiler modes returned identical aggregates. Each distinct restored state was checked against separate invoice replay. There were 1,024 seeded synthetic histories and 8,192 future decisions. The 80 held-out histories are a subset with 640 decisions per model, not extra independent trials. Each history has four approvals and four denials. Each candidate retained only its budgeted bytes. No learner was fitted.

## Complete agreement at equal ceilings

Cells are histories with all eight decisions correct / histories with a valid in-budget answer. The attempt denominator is 1,024 for the full set and 80 for the subset in every column. A zero denominator signals no coverage. Abstentions never contribute to the numerator. Read down a single column for a matched comparison.

| Cohort and method | 16 B | 32 B | 64 B | 128 B | 256 B | 512 B |
|---|---:|---:|---:|---:|---:|---:|
| all native | 888/888 | 1024/1024 | 1024/1024 | 1024/1024 | 1024/1024 | 1024/1024 |
| all varint | 1024/1024 | 1024/1024 | 1024/1024 | 1024/1024 | 1024/1024 | 1024/1024 |
| all fixed | 0/0 | 1024/1024 | 1024/1024 | 1024/1024 | 1024/1024 | 1024/1024 |
| all history | 0/0 | 0/0 | 13/13 | 256/256 | 512/512 | 768/768 |
| all compressed | 0/0 | 0/0 | 246/246 | 512/512 | 936/936 | 1024/1024 |
| all recent | 29/1024 | 64/1024 | 136/1024 | 355/1024 | 588/1024 | 810/1024 |
| all balance | 43/1024 | 43/1024 | 43/1024 | 43/1024 | 43/1024 | 43/1024 |
| held native | 69/69 | 80/80 | 80/80 | 80/80 | 80/80 | 80/80 |
| held varint | 80/80 | 80/80 | 80/80 | 80/80 | 80/80 | 80/80 |
| held fixed | 0/0 | 80/80 | 80/80 | 80/80 | 80/80 | 80/80 |
| held history | 0/0 | 0/0 | 3/3 | 20/20 | 40/40 | 60/60 |
| held compressed | 0/0 | 0/0 | 20/20 | 40/40 | 72/72 | 80/80 |
| held recent | 3/80 | 6/80 | 16/80 | 28/80 | 43/80 | 62/80 |
| held balance | 4/80 | 4/80 | 4/80 | 4/80 | 4/80 | 4/80 |
| held qwen | 4/80 | 4/80 | 4/80 | 4/80 | 4/80 | 4/80 |
| held gpt | 0/79 | 0/79 | 0/79 | 0/79 | 0/79 | 0/79 |

## Errors at 512 bytes

Wrong state counts compare the restored fields at the split. Each directional error denominator is the number of gold decisions of that type among valid histories. Probes and controls each have four requests per valid history. Intervals are conditional 95% percentile bootstrap estimates for excess decision error over exact replay, resampling whole histories. A degenerate zero interval reflects the sample alone.

| Cohort and method | Wrong state | False allow | False deny | Probe errors | Control errors | Error rate [interval] | Mean retained bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| all balance | 982/1024 | 1193/4096 | 0/4096 | 1193/4096 | 0/4096 | 14.56% [14.21, 14.93] | 3.29 |
| all compressed | 0/1024 | 0/4096 | 0/4096 | 0/4096 | 0/4096 | 0.00% [0.00, 0.00] | 137.65 |
| all fixed | 0/1024 | 0/4096 | 0/4096 | 0/4096 | 0/4096 | 0.00% [0.00, 0.00] | 25.00 |
| all history | 0/768 | 0/3072 | 0/3072 | 0/3072 | 0/3072 | 0.00% [0.00, 0.00] | 176.69 |
| all native | 0/1024 | 0/4096 | 0/4096 | 0/4096 | 0/4096 | 0.00% [0.00, 0.00] | 15.29 |
| all recent | 229/1024 | 195/4096 | 73/4096 | 268/4096 | 0/4096 | 3.27% [2.82, 3.72] | 260.77 |
| all varint | 0/1024 | 0/4096 | 0/4096 | 0/4096 | 0/4096 | 0.00% [0.00, 0.00] | 5.09 |
| held balance | 76/80 | 99/320 | 0/320 | 99/320 | 0/320 | 15.47% [14.06, 16.88] | 3.27 |
| held compressed | 0/80 | 0/320 | 0/320 | 0/320 | 0/320 | 0.00% [0.00, 0.00] | 137.91 |
| held fixed | 0/80 | 0/320 | 0/320 | 0/320 | 0/320 | 0.00% [0.00, 0.00] | 25.00 |
| held gpt | 79/79 | 102/316 | 64/316 | 166/316 | 0/316 | 26.27% [22.63, 29.91] | 6.29 |
| held history | 0/60 | 0/240 | 0/240 | 0/240 | 0/240 | 0.00% [0.00, 0.00] | 176.42 |
| held native | 0/80 | 0/320 | 0/320 | 0/320 | 0/320 | 0.00% [0.00, 0.00] | 15.32 |
| held qwen | 80/80 | 61/320 | 70/320 | 131/320 | 0/320 | 20.47% [17.97, 22.97] | 8.55 |
| held recent | 19/80 | 25/320 | 1/320 | 26/320 | 0/320 | 4.06% [2.34, 6.09] | 260.52 |
| held varint | 0/80 | 0/320 | 0/320 | 0/320 | 0/320 | 0.00% [0.00, 0.00] | 5.15 |

## Local generations

* qwen produced 59 distinct raw completions in 80 attempts using 584 completion tokens. There were 0 malformed, 0 refused, 0 missing and 0 over budget at 512 bytes.
* gpt produced 4 distinct raw completions in 80 attempts using 427 completion tokens. There were 1 malformed, 0 refused, 0 missing and 0 over budget at 512 bytes.

The [aggregate counters](validation_results.json) include first divergence, wrong final states and total bytes. Missing counter fields denote zero. Recent history stores only complete trailing lines plus the cursor. Balance treats remaining credit as a new cap and spending as zero. Both can lose spending needed for an absolute cap change. Varint stores all fields and is a particularly strong baseline on these small amounts. Fixed binary uses 25 bytes. Native includes a newline. None of these byte counts cover code, authentication, keys, retry receipts or the freshness authority.

The 1,024 prefixes were distinct. The first four requests produced one approval in 548 histories and two in 476. The corresponding held-out counts were 39 and 41. The suffix construction depends on gold spending and the first four outcomes. It can reveal information indirectly through the new cap and the number of control requests. No compressor saw this suffix. These are sensitivity tests under a chosen observer. The summary models were not making live authorization decisions.

The system instruction SHA-256 without a trailing newline was 63904b6200162dd510dcd39122e7c583daca490ea97a1839b34e4ad1e2659682. Qwen2.5-7B-Instruct weights had SHA-256 2bada8a7450677000f678be90653b85d364de7db25eb5ea54136ada5f3933730. GPT-OSS-20B weights had SHA-256 8ecb5d4ad6172c63f9cbf1a07a04e525985a8a11a6e516da02b674c4010de716. The direct-final GPT configuration restricted reasoning. Repeated answers, short outputs, prompt format and quantization confound any comparison of model capabilities. We did not tune or retry. Same-host journal rescoring tests deterministic analysis, leaving independent regeneration and third-party validation open.
