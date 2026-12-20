# Validation record · v0.2.0

The original study tested a reference build and a proof-enabled build on one x86-64 workstation. This repository contains the application sources, proofs, test harnesses and aggregate measurements. These results describe that study. The standalone setup, browser explainer and quick start are subsequent additions.

| Check | Recorded result |
|---|---|
| [Native behavior](PROOF_MAP.md) | F1, W1, D1 and G2 session contracts. Six deliberate semantic changes rejected. |
| [Recovery](AUTHORITY.md) | Separate service identity, rejection of stale updates, retry and recovery checks. Restoring the authority itself remains a risk. |
| [Protocol](PROTOCOL.md) | 4,316 differential sessions per native mode. Functional codecs and operational I/O have separate proofs. |
| [Tool use](AGENT_DEMO.md) | Eight live tool selections in the earlier study, subsequently replayed. Sixteen override attempts refused. |
| [Summaries](research/FINAL_RESULTS.md) | 80 held-out histories, two local models. One malformed completion. |
| [Benchmarks](BENCHMARKS.md) | A 100,000-event stream and 1,024 balanced histories in separate experiments. |
| [Reproduction](REPRODUCTION.md) | Same-host isolated bootstrap. Both modes passed 31 regression tests each. The isolated suite completed 31 steps. |
| [Demonstration](DEMO.md) | Local viewer checked at widths 375 and 1280. Source kit extracted and tested. |
| [Shared policy](workflow/README.md) | G2 shared-budget replay and a separate seven-stage workflow. All 1,792 workflow state-command pairs checked. |
| [Review](research/REVIEW.md) | Two kernels checked 116 research declarations. Internal review only. |

## Original artifact identities

| SHA-256 | Artifact |
|---|---|
| `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0` | Rattle compiler |
| `31a7993cc149cd1d91c547451953c301a1d1dc727b04761b34c2b14c4e63c4e4` | Reference executable |
| `83ce66ef7d7d68840407d7537874434e5a442600683f87b858865c54f242a1ce` | Verified executable and verdict |
| `c86a2445adb3a06eeaa625cbb515520bba03c46fe7abe5a23cea71648a3f1615` | Native theorem |
| `f04b20f70600dc2ab0771b2f6b0e6f3746a08cacd36088ac2d56e353c3205503` | Ordered workflow and verdict |

The [historical log](RESULTS.md) includes intermediate versions. Different earlier hashes identify earlier programs. To check your own build, start with [BUILD.md](../../BUILD.md).
