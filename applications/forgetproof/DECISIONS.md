# Decisions

- Preserve the upstream bootstrap and run the desktop wrapper under its lock. Compare source identity and compiler checksum before reuse. Keep build outputs local.
- Keep the Rattle transition authoritative for native decisions. Use Python replay as an independent comparator and AnTT for mathematical claims.
- Scope the experiment to synthetic F1 purchases in cents, G2 shared cent budgets and D1 disclosure counts. History elimination means the next policy transition does not need past events. It implies no physical erasure guarantee.
- Treat an entire failed stream as invalid. Never expose a provisional decision as a committed result.
- Separate a restorable application copy from an authoritative host database. A valid old MAC alone cannot establish freshness. Use a single SQLite transaction across the pair and refuse diverging copies until explicit host recovery. This moves the rollback assumption to a separately protected file. It does not supply hardware-backed monotonic storage.

## Scope of the Open Research Release

The original study used same-host isolated reproduction, separate process identities and local inference. A fresh compiler build tests reproducibility under shared hardware and kernel assumptions. A separately credentialed local authority can reject rollback of application state while its own head survives. A common administrator can restore or modify both domains. Independent physical validation and third-party review remain future work.

The native entry contract uses a relation on actual syscall logs. A completed turn extends the state invariant only after its announcement succeeds. A partial response never licenses a durable effect. Header rejection and partial checkpoint output have separate failure paths. The pure canonical image and replay proofs remain inspectable without the compiler's OS libraries.

The private review kit is source-only with a pinned binary install step. It includes the top-level license and notice and keeps the full toolchain, dependencies and third-party licensing material in the authorized checkout. Use the recorded archive hash as an integrity reference. A manifest inside an untrusted archive is insufficient by itself.

## Final validation boundary

Keep policy memory, authenticated recovery and audit history separate in all size claims. Compare equal byte ceilings, count abstentions, include strong exact-state baselines and score local completions without retries. Freeze the original protocol and report controlled outcomes separately. Use a distinct ordered workflow to test transfer of the replay technique. Preserve the original compiler, use the previously bootstrapped isolated clone and rescore fixed private model journals. This tests deterministic reproduction and leaves inference reproducibility across hardware open.
