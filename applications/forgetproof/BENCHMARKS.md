# Benchmarks

The [prior measurements](RESULTS.md) cover the earlier cloud runs. The 41,909-byte history and 104-byte snapshot used JSON and repeated denials. The 9,899-byte stream and 24-byte checkpoint used F1 framing. Neither comparison includes audit storage.

For desktop replication, report compiler mode, seed, event and decision counts, encoded bytes, mismatches against independent replay and timing conditions. Compare representations on the same prefixes and suffixes. Keep timing separate from deterministic output.

## Desktop reference experiment

From the repository root run

```bash
python3 -B -m applications.forgetproof.experiment benchmark applications/forgetproof/.build/forgetproof-reference
```

Two CPython 3.12.3 runs yielded identical JSON on the Stage 0 binary identified in RESULTS.md. Each family uses seeds 0 through 63 inclusive. Each trial draws 128 prefix events followed by 32 future events. Edits samples grant, revoke, limit and purchase uniformly. Requests uses respective weights 1, 1, 1, 16. Limits are uniform from 0 through 1,000 cents. Purchases are uniform from 1 through 100 cents. These are synthetic distributions.

The comparator recomputes approved spending from a list of past purchases. Each candidate resumes in a fresh native process from its own F1 state and processes the same suffix. Errors include cascading effects of earlier mistakes. A false approval can consume funds and produce a later false denial.

| Family | Prefix bytes | Future requests | Replay approvals |
|---|---:|---:|---:|
| Edits | 56,012 | 515 | 83 |
| Requests | 64,301 | 1,753 | 144 |

| Family | Memory | F1 bytes | False approvals | False denials |
|---|---|---:|---:|---:|
| Edits | ForgetProof | 1,072 | 0 | 0 |
| Edits | Assume grant | 1,072 | 8 | 1 |
| Edits | Headroom | 863 | 96 | 0 |
| Edits | Recent 8 | 955 | 109 | 0 |
| Requests | ForgetProof | 1,081 | 0 | 0 |
| Requests | Assume grant | 1,081 | 28 | 6 |
| Requests | Headroom | 857 | 199 | 0 |
| Requests | Recent 8 | 872 | 254 | 27 |

Assume grant forces permission on. Headroom keeps permission and sets the cap to nonnegative remaining funds with zero prior spend. Recent 8 replays the last eight events from an empty account, then restores the original cursor. Every method uses the same F1 wire format including LF. Prefix bytes include NEW and LF framing. Totals exclude emitted decisions, keys, host storage, and any history needed to construct the baseline. The benchmark checks final state equality for ForgetProof as well as decisions. It measures representation size and fidelity, with no inference about latency, language model behavior or population error rates.

## Proof-enabled replication

After adding the native contracts, reran the command with each of .build/forgetproof-reference and .build/forgetproof-verified. Both reproduced every table entry. The only JSON difference was the executable SHA-256. See [the final hashes](RESULTS.md#strengthened-contracts-and-final-replication). This is a same-host cross-build check using the independent replay implementation. No external replication has been performed.

## Expanded experiment

Run `python3 -B -m applications.forgetproof.research.benchmark` with both executables installed. [Raw aggregate metrics](research/benchmark_results.json) contain SHA-256, per-cut first mismatch positions and intervals. The validation workstation used a Xeon W-2255 with 20 logical CPUs, Ubuntu 24.04.4 WSL2, kernel 6.6.87.1, CPython 3.12.3 and 47 GiB RAM. See RESULTS.md for the compiler. The independent signed-credit oracle agreed with slow replay on all 32 small histories.

Seeds 0–31 choose prefixes 16, 128 or 512 and suffixes 8, 32 or 64. Cut at half the prefix and at the prefix. Four edit distributions include consecutive revocations and amounts adjacent to common caps. Both cuts contribute requests, so requests overlap. Two thousand paired bootstrap draws with seed 1701 resample the 32 independent seed groups, keeping both cuts together. Intervals are empirical error differences from ForgetProof and exclude uncertainty about other distributions.

| Method | False approvals / 2,192 | False denials / 375 | Cuts differing / 64 | Final states wrong / 64 | Checkpoint bytes |
|---|---:|---:|---:|---:|---:|
| ForgetProof | 0 | 0 | 0 | 0 | 989 |
| Exact fields | 0 | 0 | 0 | 0 | 989 |
| Assume grant | 18 | 2 | 9 | 9 | 989 |
| Headroom | 58 | 0 | 24 | 56 | 850 |
| Recent 2 | 67 | 31 | 39 | 57 | 819 |
| Recent 8 | 63 | 5 | 26 | 48 | 886 |
| Recent 32 | 39 | 0 | 16 | 40 | 939 |

All 448 candidate runs had valid responses. Both binaries produced identical deterministic results. Seed 712 yielded 982,202 input bytes across 100,000 events, 35,183 requests, 100 approvals and a 19-byte checkpoint. The low approval rate limits extrapolation. The separately timed whole pipe includes process startup and output capture but excludes generation and oracle computation.

| Mode | Events/s | Fresh process p50/p95/p99 µs | Warm pipe p50/p95/p99 µs |
|---|---:|---:|---:|
| Reference | 172,231 | 910 / 1198 / 1308 | 92 / 192 / 269 |
| Verified | 235,149 | 832 / 1093 / 1248 | 62 / 130 / 209 |

One throughput run per binary. Fresh means 100 process launches including empty state round trip, with normal filesystem caches. The warm measurement uses 1,000 single purchase exchanges after 100 warm-ups in one process. The child RSS high-water marks were 43,040 then 46,480 KiB. These cumulative OS child maxima can include fork overhead and earlier children. They do not isolate native working set. Separately, the D1 authority after 1,003 commits occupied 147,456 file bytes plus a 93-byte JSON client head. This includes the key, predecessor and retry store after journals closed. It excludes filesystem allocation overhead and operator backups. Retry storage grows even when the policy checkpoint does not.

### Shared budget regression

Run `python3 -B -m applications.forgetproof.research.group_check` from the repository root. Seed 8471 generates eight interleaved histories plus one fixed u64 boundary case. Each mode matched an invoice-summing independent oracle for all 364 cuts (8 × 44 + 12). This checks decisions and final state after restart. A separate verified-mode transaction test races the last cent and a withdrawal, checks retry after reopening, rejects stale and cross-account requests and checks migration and expiry. These are synthetic correctness checks, without timing or population estimates.

## Whole-session differential check

After the preview merge, a separate [line-oriented Python decoder](research/session_oracle.py) was implemented from the protocol. It imports no application parser, policy or proof definitions. It searches the ordered W1 experiment shapes at the cent breakpoints induced by the two balances and spends. The implementation was written with knowledge of the original system, so this is internal cross-checking.

Run `python3 -B -m applications.forgetproof.research.session_check` from the repository root with both binaries installed. To inspect one synthetic case, pipe its bytes into `python3 -B -m applications.forgetproof.research.session_oracle`. A nonzero exit invalidates every output byte.

Seed 40813 covers complete streams, LF truncation, invalid bytes, sequence errors and overflow. The W1 generator exhausts the ordered pairs of 18 small field combinations at horizons 0–3, then adds u64 boundary and malformed cases. A set removes duplicate inputs. Seven hand-written examples check the oracle first. Each mode matched status, stdout and empty stderr for all 4,316 cases.

| Outcome | Distinct sessions per mode |
|---|---:|
| Accepted NEW / F1 / D1 / G2 | 6 / 113 / 117 / 114 |
| W1 witness / NONE | 720 / 723 |
| Invalid with no output | 1,515 |
| Invalid after emitting a decision prefix | 1,008 |

The test pins SHA-256 `5394433bf1a47ac70be33aaadb006fe6abbbc07f6aa3e1cbf2ba311b4c9082a7` over inputs in ascending length and byte order. For each input it hashes the input, one-byte exit code and stdout, each preceded by a four-byte big-endian length. The comparison covers normal finite pipes. It cannot observe the exact number of reads before rejection, prove general equivalence, simulate a blocked operation or replace the partial-write controls.

## Final balanced challenge

See the [six byte budgets, coverage, errors and uncertainty](research/FINAL_RESULTS.md) and [aggregate counters](research/validation_results.json). The [protocol](research/VALIDATION.md) fixes inputs and inference parameters. This is a distinct synthetic workload. Do not pool its denominators with earlier experiments.
