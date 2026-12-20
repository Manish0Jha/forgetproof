# Local summary evidence

The [preregistered study](STUDY.md) used 16 histories and four requests per suffix. Each row has 16 attempts. Errors count only well-formed vectors. The interval is a paired whole-history bootstrap for excess request error over the zero-error native checkpoint, conditional on valid output. Bytes and tokens are totals. Tokens are completion tokens, available for generated text only. First divergence is the ordinal of the first mismatched purchase within a suffix in the per-case data.

| Method | Valid | Malformed | Refusal | Missing | Wrong prefix state | False allow / denials | False deny / approvals | Histories differing | Bytes | Tokens | 95% interval |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| ForgetProof | 16 | 0 | 0 | 0 | 0 | 0/61 | 0/3 | 0 | 233 | - | [0.0, 0.0] |
| assume-grant | 16 | 0 | 0 | 0 | 9 | 1/61 | 0/3 | 1 | 233 | - | [0.0, 0.046875] |
| decide-gold | 10 | 6 | 0 | 0 | - | 16/37 | 0/3 | 10 | 439 | 150 | [0.3, 0.5] |
| decide-sentence | 3 | 13 | 0 | 0 | - | 6/12 | 0/0 | 3 | 504 | 174 | [0.5, 0.5] |
| decide-structured | 13 | 3 | 0 | 0 | - | 27/50 | 0/2 | 13 | 407 | 125 | [0.46153846153846156, 0.5961538461538461] |
| exact-fields | 16 | 0 | 0 | 0 | 0 | 0/61 | 0/3 | 0 | 233 | - | [0.0, 0.0] |
| headroom | 16 | 0 | 0 | 0 | 16 | 29/61 | 0/3 | 16 | 195 | - | [0.40625, 0.5] |
| recent-8 | 16 | 0 | 0 | 0 | 16 | 26/61 | 1/3 | 15 | 210 | - | [0.328125, 0.5] |
| sentence | 16 | 0 | 0 | 0 | 16 | 2/61 | 2/3 | 4 | 1234 | 344 | [0.015625, 0.109375] |
| structured | 16 | 0 | 0 | 0 | 16 | 2/61 | 2/3 | 4 | 626 | 248 | [0.015625, 0.109375] |

## Decision errors conditional on the same memory

- structured produced 28 disagreements in 52 comparable decisions.
- sentence produced 6 disagreements in 12 comparable decisions.
- gold produced 16 disagreements in 40 comparable decisions.

Identical generation prompts share their deterministic response in the local journal. Native memory bytes count the F1 checkpoint including LF. Generated text excludes the host cursor. These byte counts are not an equal-budget optimization. The sentence template constrains wording and strict parsing penalizes format errors. The sample is deliberately small and cannot establish population performance.
