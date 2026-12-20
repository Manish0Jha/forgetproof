# Review protocol and self-review

Third-party review and independent physical validation are pending. No external reviewer has been contacted.

1. Pin the revision, compiler identity and tool versions. Inspect the source diff and verdict before trusting binaries.
2. Derive the legal event language independently. Challenge zero and maximum values, reduced caps, late failures, exhausted cursors and the meaning of NONE.
3. Trace each theorem to its hypotheses and the generated contract. Try a wrong literal output byte as well as the required negative controls.
4. Attempt replay after withdrawal, repeated IDs across accounts, a stopped authority, restored authority state and racing edits.
5. Recompute denominators by seed including malformed outputs. Compare the exact-fields method. Reproduce without the original caches.
6. Record severity, revision, reproduction command, expected and actual behavior, resolution, retest and reviewer identity in a private review record.

| Self-review observation | Response | Status |
|---|---|---|
| Draft described the entry as unconfined after channel contracts landed | Updated the claim and linked the generated guarantee | Corrected |
| A matching decision can hide a wrong state | Reported both outcomes and the exact-fields tie | Corrected |
| Private temporary directory prevented traversal by the distinct test client | Use a dedicated directory below /tmp for that test and repeat | Passed |
| One client could otherwise replay the other member's request ID | Bind the effective tag and ordered UID pair, test cross-client reuse | Passed |
| A different literal byte could preserve Step | Pin Session, check the complete record writers and change ALLOW to ALLOX in a compiler control | Rejected by word obligation |

## Final internal challenge

Run `python3 -B -m applications.forgetproof.research.falsify` from the root after building both modes and the workflow. The following attempts to extend the claim have concrete answers.

| Attempt | Observation and disposition |
|---|---|
| Save fewer distinctions at the last legal events | Both binaries distinguished the one-, two- and three-event witness pairs at the u64 endpoint. Each pair collides when one fewer event remains. Keep the horizon qualification. |
| Recover every input field from decisions | Caps below spending and permission after maximum spend can be indistinguishable. Keep exact fields for ledgers. |
| Ask whether consent was ever granted | Grant followed by revoke has the same F1 checkpoint as revoke twice. This query requires additional evidence. Changing policy after forgetting can be irreversible. |
| Treat the workflow as an authentication service | Command 52 fails from new and succeeds from a fabricated ready byte. Never expose the raw simulator as an authorization endpoint. |
| Accept plausible but invalid summaries | Empty, refusal, leading zero, invalid flag and overflow cases are rejected. Varint boundary round trips were checked separately. These experimental codecs have trusted producers. |

We also narrowed the premise of the minimal-store theorem to require exact behavior only on bounded accounts. Both kernels accepted the stronger result. The general counting argument is separate. This review shares the implementation team and hardware. It cannot rule out a common misunderstanding of the intended policy.
